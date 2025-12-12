"""
File 3: main_drawing_v2.py (V2 - MAJOR IMPROVEMENTS)
Complete professional engineering drawing generator matching reference PDF
WITH: Proper sections, clipped hatching, coordinate grid, GD&T, full annotations
"""

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon
from matplotlib.gridspec import GridSpec
import numpy as np
import sys
import os

from drawing_core_v2 import DrawingCoreV2, LINE_WEIGHTS, SECTION_LABELS
from drawing_annotations_v2 import DrawingAnnotationsV2


class ProfessionalDrawingV2(DrawingCoreV2):
    """Complete professional engineering drawing generator V2"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.annotations = DrawingAnnotationsV2()
    
    def create_view(self, ax, view='front', show_hidden=True, show_title=True,
                   show_centerlines=True, show_datums=False, show_grid=False):
        """Create a single orthographic view"""
        
        # Get visible and hidden edges
        visible_edges, hidden_edges = self._classify_edges(view)
        
        # Draw visible edges
        for edge_points in visible_edges:
            projected = self.project_to_2d(edge_points, view)
            ax.plot(projected[:, 0], projected[:, 1], 'k-',
                   linewidth=LINE_WEIGHTS['thick'],
                   solid_capstyle='round', zorder=3)
        
        # Draw hidden edges (dashed)
        if show_hidden:
            for edge_points in hidden_edges:
                projected = self.project_to_2d(edge_points, view)
                ax.plot(projected[:, 0], projected[:, 1], 'k--',
                       linewidth=LINE_WEIGHTS['medium'],
                       dashes=[6, 3], alpha=0.5, zorder=2)
        
        # Get bounds
        bounds = self.get_view_bounds(view)
        margin = max(bounds['width'], bounds['height']) * 0.35
        
        # Add centerlines
        if show_centerlines and view != 'isometric':
            self.annotations.add_centerlines(ax, bounds['xmin'], bounds['xmax'],
                                            bounds['ymin'], bounds['ymax'], margin)
        
        # Add coordinate grid
        if show_grid and view != 'isometric':
            grid_values = self.get_coordinate_grid_values()
            self.annotations.add_coordinate_grid(ax, grid_values, view, bounds)
        
        # Add datums
        if show_datums and view != 'isometric':
            self._add_view_datums(ax, view, bounds, margin)
        
        # Set title
        if show_title:
            titles = {
                'front': 'FRONT VIEW', 'top': 'TOP VIEW',
                'side': 'RIGHT SIDE VIEW', 'isometric': 'ISOMETRIC VIEW'
            }
            ax.set_title(titles.get(view, f'{view.upper()} VIEW'),
                        fontsize=11, fontweight='bold', pad=6)
        
        ax.set_aspect('equal')
        ax.axis('off')
        
        return bounds, margin
    
    def _classify_edges(self, view):
        """Classify edges as visible or hidden for a view"""
        visible = []
        hidden = []
        
        # View direction determines visibility
        if view == 'front':
            # Looking from +Y direction, edges with higher Y are in front
            y_center = self.bbox['center_y']
            for edge in self.edges:
                avg_y = np.mean(edge[:, 1])
                if avg_y >= y_center:
                    visible.append(edge)
                else:
                    hidden.append(edge)
        elif view == 'top':
            # Looking from +Z, edges with higher Z are visible
            z_center = self.bbox['center_z']
            for edge in self.edges:
                avg_z = np.mean(edge[:, 2])
                if avg_z >= z_center:
                    visible.append(edge)
                else:
                    hidden.append(edge)
        elif view == 'side':
            # Looking from +X
            x_center = self.bbox['center_x']
            for edge in self.edges:
                avg_x = np.mean(edge[:, 0])
                if avg_x >= x_center:
                    visible.append(edge)
                else:
                    hidden.append(edge)
        else:
            # Isometric - show all
            visible = self.edges
        
        return visible, hidden
    
    def _add_view_datums(self, ax, view, bounds, margin):
        """Add datum symbols to a view"""
        xmin, xmax = bounds['xmin'], bounds['xmax']
        ymin, ymax = bounds['ymin'], bounds['ymax']
        
        if view == 'front':
            # Datum A at bottom
            self.annotations.add_datum_symbol(ax, (xmin + xmax)/2, ymin - margin*0.2, 'A')
            # Datum C at left
            self.annotations.add_datum_symbol(ax, xmin - margin*0.2, (ymin + ymax)/2, 'C')
        elif view == 'top':
            # Datum B at back
            self.annotations.add_datum_symbol(ax, (xmin + xmax)/2, ymax + margin*0.15, 'B')
            # Datum C at left
            self.annotations.add_datum_symbol(ax, xmin - margin*0.2, (ymin + ymax)/2, 'C')
        elif view == 'side':
            # Datum A at bottom
            self.annotations.add_datum_symbol(ax, (xmin + xmax)/2, ymin - margin*0.2, 'A')
            # Datum B at back
            self.annotations.add_datum_symbol(ax, xmax + margin*0.15, (ymin + ymax)/2, 'B')
    
    def create_section_view(self, ax, section_name='A-A', show_hatching=True):
        """Create a section view using proper section() data"""
        
        section_data = self.get_section_data(section_name)
        
        if section_data is None:
            ax.text(0.5, 0.5, f'SECTION {section_name}\nNO DATA',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=10, fontweight='bold')
            ax.axis('off')
            return
        
        # Draw section edges
        for edge_2d in section_data['edges']:
            ax.plot(edge_2d[:, 0], edge_2d[:, 1], 'k-',
                   linewidth=LINE_WEIGHTS['thick'], zorder=3)
        
        # Add hatching (properly clipped!)
        if show_hatching:
            self.annotations.add_clipped_hatching(ax, section_data, angle=45, spacing=4)
        
        # Add centerlines
        bounds = section_data['bounds']
        center_x = (bounds['xmin'] + bounds['xmax']) / 2
        center_y = (bounds['ymin'] + bounds['ymax']) / 2
        margin = max(bounds['xmax'] - bounds['xmin'], bounds['ymax'] - bounds['ymin']) * 0.2
        
        ax.plot([bounds['xmin'] - margin, bounds['xmax'] + margin], [center_y, center_y],
               'b-.', linewidth=LINE_WEIGHTS['thin'], alpha=0.7, zorder=1)
        ax.plot([center_x, center_x], [bounds['ymin'] - margin, bounds['ymax'] + margin],
               'b-.', linewidth=LINE_WEIGHTS['thin'], alpha=0.7, zorder=1)
        
        # Set limits
        ax.set_xlim(bounds['xmin'] - margin*2, bounds['xmax'] + margin*2)
        ax.set_ylim(bounds['ymin'] - margin*2, bounds['ymax'] + margin*2)
        
        ax.set_aspect('equal')
        ax.axis('off')
        ax.set_title(f'SECTION {section_name}\nSCALE 1:1', fontsize=10, fontweight='bold', pad=5)
    
    def create_complete_drawing(self, output_file='drawing_v2.png'):
        """Create complete drawing sheet matching reference PDF layout"""
        
        print(f"\n{'='*70}")
        print("GENERATING PROFESSIONAL ENGINEERING DRAWING V2")
        print(f"{'='*70}")
        
        # Create large figure (A1/A0 landscape)
        fig = plt.figure(figsize=(48, 34), facecolor='white', dpi=120)
        
        # Grid layout similar to reference PDF:
        # Row 0: Front View (large) | Isometric View
        # Row 1: Top View | Side View | Section A-A | Section B-B
        # Row 2: Section C-C | Section D-D | Notes | Title Block
        
        gs = GridSpec(3, 4, figure=fig, 
                     height_ratios=[1.3, 1.0, 0.8],
                     width_ratios=[1.3, 1.0, 1.0, 1.0],
                     hspace=0.12, wspace=0.10)
        
        # =====================================================================
        # ROW 0: FRONT VIEW + ISOMETRIC
        # =====================================================================
        
        # Front View (large, spans 2 columns)
        ax_front = fig.add_subplot(gs[0, 0:2])
        bounds_front, margin_front = self.create_view(
            ax_front, 'front', show_hidden=True, 
            show_datums=True, show_grid=True
        )
        
        # Add section line indicator for A-A
        y_section = (bounds_front['ymin'] + bounds_front['ymax']) / 2
        self.annotations.add_section_line(
            ax_front, 
            bounds_front['xmin'] + bounds_front['width'] * 0.15,
            bounds_front['xmax'] - bounds_front['width'] * 0.15,
            y_section, 'A'
        )
        
        # Add overall dimensions
        self.annotations.add_overall_dimensions(ax_front, bounds_front, margin_front)
        
        # Add key dimensions from detected features
        dims = self.get_key_dimensions()
        
        # Add some intermediate dimensions based on key positions
        if len(self.features['key_x_positions']) >= 3:
            x_pos = self.features['key_x_positions']
            for i in range(min(3, len(x_pos) - 1)):
                if i < len(x_pos) - 1:
                    x1, x2 = x_pos[i], x_pos[i+1]
                    self.annotations.add_dimension(
                        ax_front, (x1, bounds_front['ymax']), (x2, bounds_front['ymax']),
                        x2 - x1, offset=margin_front * (0.2 + 0.1*i), 
                        orientation='horizontal'
                    )
        
        # Set view limits
        ax_front.set_xlim(bounds_front['xmin'] - margin_front,
                         bounds_front['xmax'] + margin_front * 1.5)
        ax_front.set_ylim(bounds_front['ymin'] - margin_front * 1.5,
                         bounds_front['ymax'] + margin_front * 1.2)
        
        # Isometric View
        ax_iso = fig.add_subplot(gs[0, 2:4])
        self.create_view(ax_iso, 'isometric', show_hidden=False, 
                        show_centerlines=False)
        
        # =====================================================================
        # ROW 1: TOP, SIDE, SECTIONS A-A, B-B
        # =====================================================================
        
        # Top View
        ax_top = fig.add_subplot(gs[1, 0])
        bounds_top, margin_top = self.create_view(
            ax_top, 'top', show_hidden=True, show_datums=True
        )
        self.annotations.add_overall_dimensions(ax_top, bounds_top, margin_top)
        ax_top.set_xlim(bounds_top['xmin'] - margin_top,
                       bounds_top['xmax'] + margin_top * 1.5)
        ax_top.set_ylim(bounds_top['ymin'] - margin_top * 1.5,
                       bounds_top['ymax'] + margin_top * 1.2)
        
        # Side View
        ax_side = fig.add_subplot(gs[1, 1])
        bounds_side, margin_side = self.create_view(
            ax_side, 'side', show_hidden=True, show_datums=True
        )
        self.annotations.add_overall_dimensions(ax_side, bounds_side, margin_side)
        ax_side.set_xlim(bounds_side['xmin'] - margin_side,
                        bounds_side['xmax'] + margin_side * 1.5)
        ax_side.set_ylim(bounds_side['ymin'] - margin_side * 1.5,
                        bounds_side['ymax'] + margin_side * 1.2)
        
        # Section A-A
        ax_sec_a = fig.add_subplot(gs[1, 2])
        self.create_section_view(ax_sec_a, 'A-A')
        
        # Section B-B
        ax_sec_b = fig.add_subplot(gs[1, 3])
        self.create_section_view(ax_sec_b, 'B-B')
        
        # =====================================================================
        # ROW 2: SECTIONS C-C, D-D, NOTES, TITLE BLOCK
        # =====================================================================
        
        # Section C-C
        ax_sec_c = fig.add_subplot(gs[2, 0])
        self.create_section_view(ax_sec_c, 'C-C')
        
        # Section D-D or E-E
        ax_sec_d = fig.add_subplot(gs[2, 1])
        if 'D-D' in self.section_cuts:
            self.create_section_view(ax_sec_d, 'D-D')
        elif 'E-E' in self.section_cuts:
            self.create_section_view(ax_sec_d, 'E-E')
        else:
            ax_sec_d.text(0.5, 0.5, 'SECTION D-D\nNO DATA', 
                         ha='center', va='center', transform=ax_sec_d.transAxes,
                         fontsize=10, fontweight='bold')
            ax_sec_d.axis('off')
        
        # Notes Section
        ax_notes = fig.add_subplot(gs[2, 2])
        ax_notes.axis('off')
        
        part_info = {
            'filename': os.path.basename(self.step_file_path),
            'bbox_str': f"{self.bbox['width']:.1f} x {self.bbox['height']:.1f} x {self.bbox['depth']:.1f} mm"
        }
        self.annotations.add_notes_section(ax_notes, self.material, part_info)
        
        # Add surface finish symbol
        self.annotations.add_surface_finish(ax_notes, 0.75, 0.88, ra_value=3.2)
        
        # Title Block
        ax_title = fig.add_subplot(gs[2, 3])
        ax_title.axis('off')
        self.annotations.add_title_block(
            ax_title, self.part_name, self.material,
            self.drawn_by, self.revision, self.step_file_path
        )
        
        # =====================================================================
        # SHEET BORDER
        # =====================================================================
        self._add_sheet_border(fig)
        
        # Save
        plt.savefig(output_file, dpi=150, bbox_inches='tight',
                   facecolor='white', edgecolor='none', pad_inches=0.5)
        
        print(f"\n✅ DRAWING SAVED: {output_file}")
        print(f"   Sections generated: {list(self.section_cuts.keys())}")
        print(f"   Total edges: {len(self.edges)}")
        print(f"   Detected features: {len(self.features['holes'])} holes")
        print(f"{'='*70}\n")
        
        plt.close()
        return output_file
    
    def _add_sheet_border(self, fig):
        """Add standard drawing sheet border"""
        border_ax = fig.add_axes([0.01, 0.01, 0.98, 0.98], facecolor='none')
        border_ax.set_xlim(0, 1)
        border_ax.set_ylim(0, 1)
        
        # Outer border
        outer = Rectangle((0.015, 0.015), 0.97, 0.97,
                         facecolor='none', edgecolor='black',
                         linewidth=3, zorder=100)
        border_ax.add_patch(outer)
        
        # Inner margin
        inner = Rectangle((0.025, 0.025), 0.95, 0.95,
                         facecolor='none', edgecolor='black',
                         linewidth=1, zorder=100)
        border_ax.add_patch(inner)
        
        border_ax.axis('off')
    
    def create_individual_views(self, output_prefix='view_v2'):
        """Generate individual view files"""
        print(f"\nGenerating individual views...")
        
        views = ['front', 'top', 'side', 'isometric']
        
        for view in views:
            fig, ax = plt.subplots(figsize=(20, 16), facecolor='white', dpi=120)
            
            bounds, margin = self.create_view(ax, view, show_hidden=True,
                                             show_datums=(view != 'isometric'),
                                             show_grid=(view == 'front'))
            
            if view != 'isometric':
                self.annotations.add_overall_dimensions(ax, bounds, margin)
            
            ax.set_xlim(bounds['xmin'] - margin, bounds['xmax'] + margin * 1.5)
            ax.set_ylim(bounds['ymin'] - margin * 1.5, bounds['ymax'] + margin * 1.2)
            
            output_file = f"{output_prefix}_{view}.png"
            plt.savefig(output_file, dpi=150, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
            print(f"  ✓ {view.upper()}: {output_file}")
            plt.close()
        
        # Generate section views
        for section_name in list(self.section_cuts.keys())[:5]:
            fig, ax = plt.subplots(figsize=(16, 16), facecolor='white', dpi=120)
            self.create_section_view(ax, section_name)
            
            output_file = f"{output_prefix}_section_{section_name.replace('-', '')}.png"
            plt.savefig(output_file, dpi=150, bbox_inches='tight',
                       facecolor='white', edgecolor='none')
            print(f"  ✓ SECTION {section_name}: {output_file}")
            plt.close()


def main():
    """Main entry point"""
    
    # Get STEP file
    if len(sys.argv) > 1:
        step_file = ' '.join(sys.argv[1:])
    else:
        step_files = [f for f in os.listdir('.') if f.lower().endswith(('.step', '.stp'))]
        if step_files:
            step_file = step_files[0]
        else:
            print("No STEP file found!")
            sys.exit(1)
    
    if not os.path.exists(step_file):
        print(f"File not found: {step_file}")
        sys.exit(1)
    
    print(f"\n{'='*70}")
    print("PROFESSIONAL ENGINEERING DRAWING GENERATOR V2")
    print(f"{'='*70}")
    print(f"Input: {step_file}")
    
    try:
        # Create generator
        part_name = os.path.splitext(os.path.basename(step_file))[0].upper().replace('_', ' ')
        
        generator = ProfessionalDrawingV2(
            step_file,
            part_name=part_name,
            material="AS SPECIFIED",
            drawn_by="CAD SYSTEM",
            revision="A"
        )
        
        # Load and analyze
        generator.load_step_file()
        
        # Generate complete drawing
        generator.create_complete_drawing('complete_drawing_v2.png')
        
        # Generate individual views
        generator.create_individual_views('individual_v2')
        
        print("\n✅ ALL DRAWINGS GENERATED SUCCESSFULLY!")
        print(f"{'='*70}\n")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()