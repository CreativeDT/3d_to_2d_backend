"""
File 2: drawing_annotations_v2.py (V2 - MAJOR IMPROVEMENTS)
Enhanced annotations with:
- Boundary-clipped hatching (no more spiral artifacts)
- Coordinate grid matching PDF style
- Feature-based dimension placement
- Complete GD&T symbols
- Professional title block with revision history
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Polygon, FancyBboxPatch, Rectangle, 
                                 PathPatch, Arc, Wedge)
from matplotlib.path import Path
from matplotlib.collections import LineCollection
from datetime import datetime
import math
import os

from drawing_core_v2 import LINE_WEIGHTS, SECTION_LABELS


class DrawingAnnotationsV2:
    """Enhanced annotation system with proper hatching and dimensioning"""
    
    # GD&T Symbol representations
    GDT_SYMBOLS = {
        'position': '⌖', 'concentricity': '◎', 'symmetry': '⌯',
        'parallelism': '∥', 'perpendicularity': '⊥', 'angularity': '∠',
        'flatness': '⏥', 'straightness': '⏤', 'circularity': '○',
        'cylindricity': '⌭', 'profile_line': '⌒', 'profile_surface': '⌓',
        'runout': '↗', 'total_runout': '↗↗', 'diameter': 'Ø',
        'radius': 'R', 'depth': '↧', 'square': '□'
    }
    
    # =========================================================================
    # SECTION HATCHING - BOUNDARY CLIPPED (KEY IMPROVEMENT)
    # =========================================================================
    
    @staticmethod
    def add_clipped_hatching(ax, section_data, angle=45, spacing=3.0, color='black'):
        """
        Add hatching that is properly clipped to section boundary.
        This fixes the spiral/artifact issue in previous version.
        """
        if section_data is None:
            return
        
        boundary = section_data.get('boundary')
        bounds = section_data.get('bounds')
        
        if boundary is None or bounds is None:
            return
        
        xmin, xmax = bounds['xmin'], bounds['xmax']
        ymin, ymax = bounds['ymin'], bounds['ymax']
        
        # Create boundary path for clipping
        try:
            boundary_path = Path(boundary)
        except:
            return
        
        # Generate hatch lines
        width = xmax - xmin
        height = ymax - ymin
        diagonal = math.sqrt(width**2 + height**2)
        
        # Extend range to cover rotated lines
        margin = diagonal * 0.5
        
        # Calculate line positions
        rad = math.radians(angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        
        # Number of lines needed
        num_lines = int(diagonal * 1.5 / spacing) + 2
        
        hatch_lines = []
        
        center_x = (xmin + xmax) / 2
        center_y = (ymin + ymax) / 2
        
        for i in range(-num_lines, num_lines + 1):
            offset = i * spacing
            
            # Line perpendicular offset from center
            perp_x = -sin_a * offset
            perp_y = cos_a * offset
            
            # Line endpoints (extended beyond bounds)
            x1 = center_x + perp_x - cos_a * diagonal
            y1 = center_y + perp_y - sin_a * diagonal
            x2 = center_x + perp_x + cos_a * diagonal
            y2 = center_y + perp_y + sin_a * diagonal
            
            # Clip line to boundary
            clipped_segments = DrawingAnnotationsV2._clip_line_to_boundary(
                x1, y1, x2, y2, boundary_path, boundary
            )
            
            hatch_lines.extend(clipped_segments)
        
        # Draw all hatch lines
        if hatch_lines:
            lc = LineCollection(hatch_lines, colors=color, linewidths=LINE_WEIGHTS['very_thin'],
                              alpha=0.6, zorder=1)
            ax.add_collection(lc)
    
    @staticmethod
    def _clip_line_to_boundary(x1, y1, x2, y2, boundary_path, boundary_points):
        """Clip a line segment to the boundary polygon"""
        segments = []
        
        # Sample points along line
        num_samples = 100
        inside_points = []
        
        for i in range(num_samples + 1):
            t = i / num_samples
            px = x1 + t * (x2 - x1)
            py = y1 + t * (y2 - y1)
            
            # Check if point is inside boundary
            try:
                if boundary_path.contains_point((px, py)):
                    inside_points.append([px, py])
                else:
                    if len(inside_points) >= 2:
                        segments.append(inside_points)
                    inside_points = []
            except:
                pass
        
        if len(inside_points) >= 2:
            segments.append(inside_points)
        
        # Convert to line segments
        result = []
        for seg_points in segments:
            if len(seg_points) >= 2:
                result.append([seg_points[0], seg_points[-1]])
        
        return result
    
    # =========================================================================
    # CENTERLINES
    # =========================================================================
    
    @staticmethod
    def add_centerlines(ax, xmin, xmax, ymin, ymax, margin, style='standard'):
        """Add centerlines with proper styling"""
        center_y = (ymin + ymax) / 2
        center_x = (xmin + xmax) / 2
        
        # Centerline style: long dash - short dash - long dash
        dash_pattern = (10, 3, 2, 3)
        
        # Horizontal centerline
        ax.plot([xmin - margin*0.2, xmax + margin*0.2], [center_y, center_y],
               color='#2196F3', linestyle=(0, dash_pattern), 
               linewidth=LINE_WEIGHTS['thin'], alpha=0.8, zorder=1)
        
        # Vertical centerline
        ax.plot([center_x, center_x], [ymin - margin*0.2, ymax + margin*0.2],
               color='#2196F3', linestyle=(0, dash_pattern),
               linewidth=LINE_WEIGHTS['thin'], alpha=0.8, zorder=1)
    
    # =========================================================================
    # SECTION LINE INDICATORS
    # =========================================================================
    
    @staticmethod
    def add_section_line(ax, x_start, x_end, y_pos, label='A', arrow_direction='up'):
        """Add section cut line with arrows and labels on main view"""
        # Thick section line
        ax.plot([x_start, x_end], [y_pos, y_pos], 'k-', 
               linewidth=3.0, zorder=6)
        
        # Arrow size
        arrow_size = abs(x_end - x_start) * 0.03
        label_radius = arrow_size * 1.5
        
        # Arrows at ends
        arrow_dy = arrow_size * 1.5 if arrow_direction == 'up' else -arrow_size * 1.5
        
        # Left arrow
        ax.annotate('', xy=(x_start, y_pos + arrow_dy), xytext=(x_start, y_pos),
                   arrowprops=dict(arrowstyle='->', lw=2.5, color='black'), zorder=7)
        
        # Right arrow  
        ax.annotate('', xy=(x_end, y_pos + arrow_dy), xytext=(x_end, y_pos),
                   arrowprops=dict(arrowstyle='->', lw=2.5, color='black'), zorder=7)
        
        # Label circles
        label_y = y_pos + arrow_dy + label_radius * np.sign(arrow_dy)
        
        # Left label
        circle_l = Circle((x_start, label_y), label_radius,
                         facecolor='white', edgecolor='black', 
                         linewidth=2, zorder=8)
        ax.add_patch(circle_l)
        ax.text(x_start, label_y, label, ha='center', va='center',
               fontsize=11, fontweight='bold', zorder=9)
        
        # Right label
        circle_r = Circle((x_end, label_y), label_radius,
                         facecolor='white', edgecolor='black',
                         linewidth=2, zorder=8)
        ax.add_patch(circle_r)
        ax.text(x_end, label_y, label, ha='center', va='center',
               fontsize=11, fontweight='bold', zorder=9)
    
    # =========================================================================
    # COORDINATE GRID (MATCHING PDF STYLE)
    # =========================================================================
    
    @staticmethod
    def add_coordinate_grid(ax, grid_values, view='front', bounds=None):
        """Add coordinate reference grid matching PDF style"""
        if bounds is None:
            return
        
        xmin, xmax = bounds['xmin'], bounds['xmax']
        ymin, ymax = bounds['ymin'], bounds['ymax']
        margin = max(bounds['width'], bounds['height']) * 0.1
        
        # Determine which coordinates to show based on view
        if view == 'front':
            x_label = 'X'
            y_label = 'Z'
            x_values = grid_values.get('x_values', [])
            y_values = grid_values.get('z_values', [])
        elif view == 'top':
            x_label = 'X'
            y_label = 'Y'
            x_values = grid_values.get('x_values', [])
            y_values = grid_values.get('y_values', [])
        elif view == 'side':
            x_label = 'Y'
            y_label = 'Z'
            x_values = grid_values.get('y_values', [])
            y_values = grid_values.get('z_values', [])
        else:
            return
        
        # Draw grid labels along bottom
        y_bottom = ymin - margin * 0.3
        for x_val in x_values:
            if xmin <= x_val <= xmax:
                ax.text(x_val, y_bottom, f'{int(x_val)}{x_label}',
                       ha='center', va='top', fontsize=8,
                       fontweight='bold', color='#666666')
                # Small tick mark
                ax.plot([x_val, x_val], [ymin, ymin - margin*0.05],
                       'k-', linewidth=1, alpha=0.5)
        
        # Draw grid labels along left side
        x_left = xmin - margin * 0.3
        for y_val in y_values:
            if ymin <= y_val <= ymax:
                ax.text(x_left, y_val, f'{int(y_val)}{y_label}',
                       ha='right', va='center', fontsize=8,
                       fontweight='bold', color='#666666')
                # Small tick mark
                ax.plot([xmin, xmin - margin*0.05], [y_val, y_val],
                       'k-', linewidth=1, alpha=0.5)
    
    # =========================================================================
    # DATUM SYMBOLS
    # =========================================================================
    
    @staticmethod
    def add_datum_symbol(ax, x, y, label='A', size=5):
        """Add GD&T datum symbol (filled triangle with circle)"""
        # Filled triangle
        triangle_h = size * 1.5
        triangle = Polygon(
            [[x, y + triangle_h], [x - size, y], [x + size, y]],
            facecolor='black', edgecolor='black', linewidth=1.5, zorder=10
        )
        ax.add_patch(triangle)
        
        # Circle with letter
        circle_y = y - size * 1.8
        circle = Circle((x, circle_y), size * 1.3,
                        facecolor='white', edgecolor='black',
                        linewidth=2, zorder=10)
        ax.add_patch(circle)
        
        ax.text(x, circle_y, label, ha='center', va='center',
               fontsize=10, fontweight='bold', zorder=11)
    
    # =========================================================================
    # GD&T FEATURE CONTROL FRAMES
    # =========================================================================
    
    @staticmethod
    def add_feature_control_frame(ax, x, y, symbol_type, tolerance, 
                                   datums=None, diameter_symbol=False):
        """Add GD&T feature control frame"""
        if datums is None:
            datums = []
        
        cell_w = 18
        cell_h = 10
        num_cells = 2 + len(datums)
        total_w = cell_w * num_cells
        
        # Main frame
        frame = Rectangle((x, y - cell_h/2), total_w, cell_h,
                         facecolor='white', edgecolor='black',
                         linewidth=1.5, zorder=10)
        ax.add_patch(frame)
        
        # Cell dividers
        for i in range(1, num_cells):
            ax.plot([x + i*cell_w, x + i*cell_w],
                   [y - cell_h/2, y + cell_h/2],
                   'k-', linewidth=1.5, zorder=10)
        
        # Symbol
        symbol = DrawingAnnotationsV2.GDT_SYMBOLS.get(symbol_type, '?')
        ax.text(x + cell_w/2, y, symbol, ha='center', va='center',
               fontsize=10, fontweight='bold', zorder=11)
        
        # Tolerance
        tol_text = f"Ø{tolerance}" if diameter_symbol else f"{tolerance}"
        ax.text(x + cell_w*1.5, y, tol_text, ha='center', va='center',
               fontsize=9, zorder=11)
        
        # Datums
        for i, datum in enumerate(datums):
            ax.text(x + cell_w*(2.5 + i), y, datum, ha='center', va='center',
                   fontsize=10, fontweight='bold', zorder=11)
    
    # =========================================================================
    # DIMENSIONS - BASIC AND REFERENCE
    # =========================================================================
    
    @staticmethod
    def add_dimension(ax, p1, p2, value, offset=15, orientation='horizontal',
                     dim_type='standard', places_count=None):
        """
        Add dimension line with various styles:
        - standard: Normal dimension
        - basic: Boxed dimension (for GD&T basic dims)
        - reference: Dimension in parentheses
        """
        x1, y1 = p1
        x2, y2 = p2
        
        if orientation == 'horizontal':
            dim_y = max(y1, y2) + offset
            
            # Extension lines
            ax.plot([x1, x1], [y1 + 2, dim_y + 3], 'k-',
                   linewidth=LINE_WEIGHTS['very_thin'], zorder=4)
            ax.plot([x2, x2], [y2 + 2, dim_y + 3], 'k-',
                   linewidth=LINE_WEIGHTS['very_thin'], zorder=4)
            
            # Dimension line
            ax.plot([x1, x2], [dim_y, dim_y], 'k-',
                   linewidth=LINE_WEIGHTS['thin'], zorder=5)
            
            # Arrows
            arr_len = abs(x2 - x1) * 0.02
            ax.annotate('', xy=(x1 + arr_len, dim_y), xytext=(x1, dim_y),
                       arrowprops=dict(arrowstyle='-|>', lw=1.5, color='k'), zorder=5)
            ax.annotate('', xy=(x2 - arr_len, dim_y), xytext=(x2, dim_y),
                       arrowprops=dict(arrowstyle='-|>', lw=1.5, color='k'), zorder=5)
            
            # Text
            text_x = (x1 + x2) / 2
            text_y = dim_y + 3
            
        else:  # vertical
            dim_x = min(x1, x2) - offset
            
            # Extension lines
            ax.plot([x1 - 2, dim_x - 3], [y1, y1], 'k-',
                   linewidth=LINE_WEIGHTS['very_thin'], zorder=4)
            ax.plot([x2 - 2, dim_x - 3], [y2, y2], 'k-',
                   linewidth=LINE_WEIGHTS['very_thin'], zorder=4)
            
            # Dimension line
            ax.plot([dim_x, dim_x], [y1, y2], 'k-',
                   linewidth=LINE_WEIGHTS['thin'], zorder=5)
            
            # Arrows
            arr_len = abs(y2 - y1) * 0.02
            ax.annotate('', xy=(dim_x, y1 + arr_len), xytext=(dim_x, y1),
                       arrowprops=dict(arrowstyle='-|>', lw=1.5, color='k'), zorder=5)
            ax.annotate('', xy=(dim_x, y2 - arr_len), xytext=(dim_x, y2),
                       arrowprops=dict(arrowstyle='-|>', lw=1.5, color='k'), zorder=5)
            
            text_x = dim_x - 3
            text_y = (y1 + y2) / 2
        
        # Format dimension text
        if isinstance(value, float):
            text = f'{value:.1f}'
        else:
            text = str(value)
        
        if dim_type == 'reference':
            text = f'({text})'
        
        if places_count and places_count > 1:
            text = f'{text}\n{places_count}X PLACES'
        
        # Text box style
        if dim_type == 'basic':
            bbox_style = dict(boxstyle='square,pad=0.3', facecolor='white',
                            edgecolor='black', linewidth=2)
        else:
            bbox_style = dict(boxstyle='square,pad=0.3', facecolor='#FFFDE7',
                            edgecolor='black', linewidth=1.2)
        
        rotation = 90 if orientation == 'vertical' else 0
        ax.text(text_x, text_y, text, ha='center', va='center',
               fontsize=10, fontweight='bold', rotation=rotation,
               bbox=bbox_style, zorder=6)
    
    @staticmethod
    def add_diameter_callout(ax, x, y, diameter, leader_angle=45, 
                            leader_length=20, places_count=None):
        """Add diameter dimension with leader line"""
        rad = math.radians(leader_angle)
        
        # Leader line end point
        x2 = x + leader_length * math.cos(rad)
        y2 = y + leader_length * math.sin(rad)
        
        # Draw leader
        ax.plot([x, x2], [y, y2], 'k-', linewidth=LINE_WEIGHTS['thin'], zorder=4)
        ax.annotate('', xy=(x, y), xytext=(x + 5*math.cos(rad), y + 5*math.sin(rad)),
                   arrowprops=dict(arrowstyle='-|>', lw=1.5, color='k'), zorder=4)
        
        # Horizontal extension
        x3 = x2 + 15
        ax.plot([x2, x3], [y2, y2], 'k-', linewidth=LINE_WEIGHTS['thin'], zorder=4)
        
        # Dimension text
        text = f'Ø{diameter:.1f}'
        if places_count and places_count > 1:
            text += f' ({places_count}X)'
        
        ax.text(x3 + 3, y2, text, ha='left', va='center',
               fontsize=10, fontweight='bold',
               bbox=dict(boxstyle='square,pad=0.3', facecolor='white',
                        edgecolor='black', linewidth=1.2), zorder=5)
    
    # =========================================================================
    # OVERALL DIMENSIONS
    # =========================================================================
    
    @staticmethod
    def add_overall_dimensions(ax, bounds, margin):
        """Add overall bounding dimensions"""
        xmin, xmax = bounds['xmin'], bounds['xmax']
        ymin, ymax = bounds['ymin'], bounds['ymax']
        width = bounds['width']
        height = bounds['height']
        
        # Width dimension (top)
        DrawingAnnotationsV2.add_dimension(
            ax, (xmin, ymax), (xmax, ymax), width,
            offset=margin*0.5, orientation='horizontal'
        )
        
        # Height dimension (left)
        DrawingAnnotationsV2.add_dimension(
            ax, (xmin, ymin), (xmin, ymax), height,
            offset=margin*0.5, orientation='vertical'
        )
    
    # =========================================================================
    # NOTES SECTION
    # =========================================================================
    
    @staticmethod
    def add_notes_section(ax, material="STEEL", part_info=None):
        """Add comprehensive notes section matching PDF style"""
        notes = [
            "NOTES:",
            "1. ALL DIMENSIONS ARE IN mm UNLESS OTHERWISE SPECIFIED",
            f"2. MATERIAL: {material}",
            "3. SURFACE FINISH: Ra 3.2 μm UNLESS OTHERWISE NOTED",
            "4. REMOVE ALL BURRS AND SHARP EDGES",
            "5. BREAK ALL SHARP EDGES 0.5mm MAX",
            "6. TOLERANCES UNLESS OTHERWISE SPECIFIED:",
            "   LINEAR: ±0.1mm (X.X), ±0.05mm (X.XX)",
            "   ANGULAR: ±0°30'",
            "7. GEOMETRIC TOLERANCES PER ISO 1101",
            "8. SURFACE TEXTURE PER ISO 1302",
            "9. HEAT TREATMENT: AS SPECIFIED",
            "10. FIRST ANGLE PROJECTION",
            "",
            "GENERAL SPECIFICATIONS:",
            "• ALL FILLETS R2 UNLESS NOTED",
            "• ALL CHAMFERS 1x45° UNLESS NOTED",
        ]
        
        if part_info:
            notes.append("")
            notes.append(f"PART FILE: {part_info.get('filename', 'N/A')}")
            notes.append(f"BOUNDING BOX: {part_info.get('bbox_str', 'N/A')}")
        
        y_pos = 0.98
        for note in notes:
            weight = 'bold' if note.startswith(('NOTES:', 'GENERAL')) else 'normal'
            ax.text(0.02, y_pos, note, fontsize=7, family='monospace',
                   fontweight=weight, transform=ax.transAxes, zorder=11)
            y_pos -= 0.04
    
    # =========================================================================
    # TITLE BLOCK
    # =========================================================================
    
    @staticmethod
    def add_title_block(ax, part_name, material, drawn_by, revision,
                       step_file_path, scale="AS SHOWN", sheet="1 OF 1"):
        """Add professional title block with revision history"""
        
        # Main border
        border = Rectangle((0.02, 0.02), 0.96, 0.96, transform=ax.transAxes,
                          facecolor='white', edgecolor='black',
                          linewidth=2.5, zorder=10)
        ax.add_patch(border)
        
        # Title
        ax.text(0.5, 0.92, "ENGINEERING DRAWING", fontsize=14, fontweight='bold',
               ha='center', transform=ax.transAxes, zorder=11)
        
        # Divider
        ax.plot([0.02, 0.98], [0.88, 0.88], 'k-', linewidth=1.5,
               transform=ax.transAxes, zorder=11)
        
        # Part info
        part_number = os.path.splitext(os.path.basename(step_file_path))[0].upper()
        
        fields = [
            ("PART NAME:", part_name.upper() if part_name else "COMPONENT"),
            ("PART NUMBER:", part_number),
            ("MATERIAL:", material.upper() if material else "AS SPECIFIED"),
            ("MASS:", "---"),
            ("DRAWN BY:", drawn_by.upper() if drawn_by else "CAD SYSTEM"),
            ("CHECKED BY:", "---"),
            ("APPROVED:", "---"),
            ("DATE:", datetime.now().strftime("%Y-%m-%d")),
            ("SCALE:", scale),
            ("SHEET:", sheet),
            ("UNITS:", "MILLIMETERS"),
        ]
        
        y_pos = 0.82
        for label, value in fields:
            ax.text(0.05, y_pos, label, fontsize=8, fontweight='bold',
                   transform=ax.transAxes, zorder=11)
            ax.text(0.35, y_pos, str(value), fontsize=8,
                   transform=ax.transAxes, zorder=11)
            y_pos -= 0.05
        
        # Revision history section
        ax.plot([0.02, 0.98], [0.28, 0.28], 'k-', linewidth=1,
               transform=ax.transAxes, zorder=11)
        
        ax.text(0.5, 0.25, "REVISION HISTORY", fontsize=9, fontweight='bold',
               ha='center', transform=ax.transAxes, zorder=11)
        
        # Revision table
        ax.plot([0.02, 0.98], [0.22, 0.22], 'k-', linewidth=1,
               transform=ax.transAxes, zorder=11)
        
        headers = ["REV", "DATE", "DESCRIPTION", "BY"]
        x_positions = [0.08, 0.22, 0.55, 0.88]
        
        for header, x in zip(headers, x_positions):
            ax.text(x, 0.19, header, fontsize=7, fontweight='bold', ha='center',
                   transform=ax.transAxes, zorder=11)
        
        # Revision entry
        ax.text(0.08, 0.14, revision, fontsize=7, ha='center',
               transform=ax.transAxes, zorder=11)
        ax.text(0.22, 0.14, datetime.now().strftime("%Y-%m-%d"), fontsize=7, ha='center',
               transform=ax.transAxes, zorder=11)
        ax.text(0.55, 0.14, "INITIAL RELEASE", fontsize=7, ha='center',
               transform=ax.transAxes, zorder=11)
        ax.text(0.88, 0.14, drawn_by[:3].upper() if drawn_by else "CAD", fontsize=7, ha='center',
               transform=ax.transAxes, zorder=11)
        
        # First angle projection symbol
        DrawingAnnotationsV2._add_projection_symbol(ax, 0.88, 0.82)
    
    @staticmethod
    def _add_projection_symbol(ax, x, y):
        """Add first angle projection symbol"""
        size = 0.04
        
        # Truncated cone (side view)
        cone = Polygon([[x - size*0.4, y + size*0.3], 
                       [x + size*0.4, y + size*0.3],
                       [x + size*0.2, y - size*0.3],
                       [x - size*0.2, y - size*0.3]],
                      transform=ax.transAxes, facecolor='none', 
                      edgecolor='black', linewidth=1.5, zorder=11)
        ax.add_patch(cone)
        
        # Circle (front view)
        circle = Circle((x + size*1.2, y), size*0.25, transform=ax.transAxes,
                        facecolor='none', edgecolor='black', linewidth=1.5, zorder=11)
        ax.add_patch(circle)
        
        # Center dot
        ax.plot(x + size*1.2, y, 'k.', markersize=2, transform=ax.transAxes, zorder=11)
        
        ax.text(x + size*0.5, y - size*0.6, "1st ANGLE", fontsize=5, ha='center',
               transform=ax.transAxes, zorder=11)
    
    # =========================================================================
    # SURFACE FINISH SYMBOL
    # =========================================================================
    
    @staticmethod
    def add_surface_finish(ax, x, y, ra_value=3.2, size=8):
        """Add surface finish symbol (ISO 1302)"""
        # Checkmark shape
        points = [
            [x, y],
            [x + size*0.3, y - size],
            [x + size*0.6, y],
            [x + size*1.2, y]
        ]
        
        for i in range(len(points) - 1):
            ax.plot([points[i][0], points[i+1][0]],
                   [points[i][1], points[i+1][1]],
                   'k-', linewidth=1.5, zorder=10)
        
        ax.text(x + size*0.6, y + 4, f'Ra {ra_value}',
               ha='center', va='bottom', fontsize=8, zorder=10)