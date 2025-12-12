"""
FastAPI Backend for Engineering Drawing Generator
Upload STEP → Get all drawing files back
"""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import glob
from pathlib import Path
from main_drawing_v2 import ProfessionalDrawingV2

app = FastAPI(
    title="Engineering Drawing Generator",
    version="1.0"
)

# Allow CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/generate-drawing")
async def generate_drawing(file: UploadFile = File(...)):
    """
    Upload STEP file and generate engineering drawings.
    
    Returns:
    - List of all generated PNG files
    - Main file: complete_drawing_v2.png
    - Individual views: individual_v2_*.png
    """
    
    # Validate file type
    if not file.filename.lower().endswith(('.step', '.stp')):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only STEP files (.step, .stp) are allowed."
        )
    
    step_file = None
    
    try:
        # Save uploaded file
        step_file = file.filename
        contents = await file.read()
        
        with open(step_file, "wb") as f:
            f.write(contents)
        
        print(f"\n{'='*70}")
        print(f"[API] Processing: {step_file}")
        print(f"{'='*70}\n")
        
        # Get part name from filename
        part_name = Path(step_file).stem.upper().replace('_', ' ')
        
        # Generate drawings (exactly like running main_drawing_v2.py)
        generator = ProfessionalDrawingV2(
            step_file,
            part_name=part_name,
            material="AS SPECIFIED",
            drawn_by="CAD SYSTEM",
            revision="A"
        )
        
        generator.load_step_file()
        generator.create_complete_drawing('complete_drawing_v2.png')
        generator.create_individual_views('individual_v2')
        
        # Get all generated PNG files
        generated_files = glob.glob('*.png')
        generated_files = [f for f in generated_files if 
                          f.startswith('complete_drawing_v2') or 
                          f.startswith('individual_v2_')]
        
        print(f"\n[API] ✅ Generated {len(generated_files)} files")
        print(f"{'='*70}\n")
        
        return {
            "status": "success",
            "message": "Drawings generated successfully",
            "files": generated_files,
            "main_drawing": "complete_drawing_v2.png"
        }
        
    except Exception as e:
        print(f"\n[API] ❌ Error: {e}\n")
        import traceback
        traceback.print_exc()
        
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/download/{filename}")
async def download_file(filename: str):
    """Download a generated drawing file"""
    
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=filename,
        filename=filename,
        media_type="image/png"
    )


if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*70)
    print("ENGINEERING DRAWING GENERATOR API")
    print("="*70)
    print("Server running at: http://localhost:8010")
    print("Docs available at: http://localhost:8010/docs")
    print("="*70 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8010)