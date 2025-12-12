"""
File 1: drawing_core_v2.py (V2 - MAJOR IMPROVEMENTS)
Core functionality using CadQuery section() for accurate cross-sections
WITH: Proper section cutting, face-based hole detection, feature extraction
"""

import numpy as np
from collections import defaultdict
import math

try:
    import cadquery as cq
    HAS_CADQUERY = True
except ImportError:
    raise ImportError("Install: pip install cadquery matplotlib numpy")

# Line weight standards (in points) - ISO 128
LINE_WEIGHTS = {
    'thick': 2.5,      # Visible edges, outlines (0.7mm)
    'medium': 1.8,     # Hidden edges (0.5mm)
    'thin': 1.0,       # Dimensions, centerlines (0.35mm)
    'very_thin': 0.7,  # Extension lines, hatching (0.25mm)
    'extra_thin': 0.5  # Construction lines
}

# Standard section plane names
SECTION_LABELS = ['A-A', 'B-B', 'C-C', 'D-D', 'E-E', 'F-F', 'G-G', 'H-H']


class DrawingCoreV2:
    """Enhanced core class using proper CadQuery section() method"""
    
    def __init__(self, step_file_path, part_name="COMPONENT", material="STEEL", 
                 drawn_by="Engineer", revision="A"):
        self.step_file_path = step_file_path
        self.part_name = part_name
        self.material = material
        self.drawn_by = drawn_by
        self.revision = revision
        self.shape = None
        self.solid = None
        self.edges = []
        self.vertices_3d = []
        self.circles = []
        self.bbox = {}
        
        # Section cuts storage - using proper section() method
        self.section_cuts = {}
        self.section_boundaries = {}
        
        # Coordinate system / Datum references
        self.datums = {'A': None, 'B': None, 'C': None}
        self.coordinate_origin = np.array([0, 0, 0])
        
        # Feature detection
        self.features = {
            'holes': [],
            'key_x_positions': [],
            'key_y_positions': [],
            'key_z_positions': []
        }
        
        # Dimension data
        self.dimension_data = {
            'overall': {},
            'sections': [],
            'holes': [],
            'coordinates': []
        }
        
    def load_step_file(self):
        """Load STEP file and perform complete analysis"""
        print(f"\n{'='*70}")
        print(f"LOADING STEP FILE: {self.step_file_path}")
        print(f"{'='*70}")
        
        self.shape = cq.importers.importStep(self.step_file_path)
        self.solid = self.shape.val()
        bbox = self.solid.BoundingBox()
        
        self.bbox = {
            'xmin': bbox.xmin, 'ymin': bbox.ymin, 'zmin': bbox.zmin,
            'xmax': bbox.xmax, 'ymax': bbox.ymax, 'zmax': bbox.zmax,
            'width': bbox.xlen, 'height': bbox.ylen, 'depth': bbox.zlen,
            'center_x': (bbox.xmin + bbox.xmax) / 2,
            'center_y': (bbox.ymin + bbox.ymax) / 2,
            'center_z': (bbox.zmin + bbox.zmax) / 2
        }
        
        print(f"Bounding Box:")
        print(f"  X: {bbox.xmin:.1f} to {bbox.xmax:.1f} (width: {bbox.xlen:.1f} mm)")
        print(f"  Y: {bbox.ymin:.1f} to {bbox.ymax:.1f} (height: {bbox.ylen:.1f} mm)")
        print(f"  Z: {bbox.zmin:.1f} to {bbox.zmax:.1f} (depth: {bbox.zlen:.1f} mm)")
        
        # Set coordinate origin
        self.coordinate_origin = np.array([
            self.bbox['center_x'],
            self.bbox['center_y'],
            self.bbox['zmin']
        ])
        
        # Setup datums
        self._setup_datums()
        
        # Extract all edges for main views
        self._extract_all_edges()
        
        # Find key dimension positions
        self._find_key_positions()
        
        # Generate proper section cuts using section() method
        self._generate_proper_sections()
        
        # Detect features
        self._detect_features()
        
        return self
    
    def _setup_datums(self):
        """Setup datum reference frames"""
        self.datums['A'] = {
            'type': 'plane', 'axis': 'Z',
            'position': self.bbox['zmin'],
            'description': 'Bottom face (Z-min)'
        }
        self.datums['B'] = {
            'type': 'plane', 'axis': 'Y', 
            'position': self.bbox['ymax'],
            'description': 'Back face (Y-max)'
        }
        self.datums['C'] = {
            'type': 'plane', 'axis': 'X',
            'position': self.bbox['xmin'],
            'description': 'Left face (X-min)'
        }
    
    def _extract_all_edges(self):
        """Extract all edges for orthographic views"""
        print(f"\nExtracting edges...")
        
        edge_count = 0
        for edge in self.shape.edges().vals():
            try:
                points = self._sample_edge(edge, num_samples=100)
                if points is not None and len(points) > 1:
                    self.edges.append(points)
                    self.vertices_3d.extend(points.tolist())
                    edge_count += 1
            except:
                pass
        
        self.vertices_3d = np.array(self.vertices_3d) if self.vertices_3d else np.array([[0,0,0]])
        print(f"  Extracted {edge_count} edges, {len(self.vertices_3d)} vertices")
    
    def _sample_edge(self, edge, num_samples=100):
        """Sample points along an edge"""
        try:
            curve = edge._geomAdaptor()
            u_start = curve.FirstParameter()
            u_end = curve.LastParameter()
            
            points = []
            for i in range(num_samples):
                u = u_start + (u_end - u_start) * i / (num_samples - 1)
                pnt = curve.Value(u)
                points.append([pnt.X(), pnt.Y(), pnt.Z()])
            
            return np.array(points)
        except:
            return None
    
    def _find_key_positions(self):
        """Find key X, Y, Z positions for dimensioning"""
        print(f"\nFinding key dimension positions...")
        
        if len(self.vertices_3d) == 0:
            return
        
        # Collect all coordinates
        all_x = self.vertices_3d[:, 0]
        all_y = self.vertices_3d[:, 1]
        all_z = self.vertices_3d[:, 2]
        
        # Cluster to find key positions
        self.features['key_x_positions'] = self._cluster_values(all_x, tolerance=5.0)
        self.features['key_y_positions'] = self._cluster_values(all_y, tolerance=5.0)
        self.features['key_z_positions'] = self._cluster_values(all_z, tolerance=5.0)
        
        print(f"  Key X positions: {len(self.features['key_x_positions'])}")
        print(f"  Key Y positions: {len(self.features['key_y_positions'])}")
        print(f"  Key Z positions: {len(self.features['key_z_positions'])}")
    
    def _cluster_values(self, values, tolerance=5.0):
        """Cluster similar values together"""
        if len(values) == 0:
            return []
        
        sorted_vals = sorted(set(round(v, 1) for v in values))
        if len(sorted_vals) == 0:
            return []
        
        clusters = []
        current_cluster = [sorted_vals[0]]
        
        for v in sorted_vals[1:]:
            if v - current_cluster[-1] < tolerance:
                current_cluster.append(v)
            else:
                clusters.append(np.mean(current_cluster))
                current_cluster = [v]
        
        if current_cluster:
            clusters.append(np.mean(current_cluster))
        
        return sorted(clusters)
    
    def _generate_proper_sections(self):
        """Generate section cuts using CadQuery's section() method"""
        print(f"\nGenerating section cuts using section() method...")
        
        # Define section planes - Z-axis cuts (XY plane)
        z_positions = {
            'A-A': self.bbox['center_z'],
            'B-B': self.bbox['zmin'] + self.bbox['depth'] * 0.25,
            'C-C': self.bbox['zmin'] + self.bbox['depth'] * 0.75,
            'D-D': self.bbox['zmin'] + self.bbox['depth'] * 0.4,
            'E-E': self.bbox['zmin'] + self.bbox['depth'] * 0.6,
        }
        
        for name, z_pos in z_positions.items():
            section_data = self._create_section_at_z(z_pos, name)
            if section_data:
                self.section_cuts[name] = section_data
                print(f"  {name}: Z={z_pos:.1f} -> {len(section_data['edges'])} curves")
    
    def _create_section_at_z(self, z_height, name):
        """Create a section cut at specific Z height using section()"""
        try:
            # Use CadQuery's section() method - this is the KEY improvement
            section_result = self.shape.section(z_height)
            section_edges = section_result.edges().vals()
            
            if len(section_edges) == 0:
                return None
            
            # Extract 2D points from each edge
            edge_curves = []
            all_points = []
            
            for edge in section_edges:
                points = self._sample_edge(edge, num_samples=50)
                if points is not None and len(points) > 1:
                    # Project to 2D (X, Y) since we cut at Z
                    points_2d = points[:, [0, 1]]
                    edge_curves.append(points_2d)
                    all_points.extend(points_2d.tolist())
            
            if not edge_curves:
                return None
            
            all_points = np.array(all_points)
            
            # Try to build boundary polygon
            boundary = self._build_section_boundary(edge_curves)
            
            return {
                'name': name,
                'z_height': z_height,
                'edges': edge_curves,
                'all_points': all_points,
                'boundary': boundary,
                'bounds': {
                    'xmin': all_points[:, 0].min(),
                    'xmax': all_points[:, 0].max(),
                    'ymin': all_points[:, 1].min(),
                    'ymax': all_points[:, 1].max()
                }
            }
            
        except Exception as e:
            print(f"  Warning: Section {name} at Z={z_height:.1f} failed: {e}")
            return None
    
    def _build_section_boundary(self, edge_curves):
        """Build closed boundary polygon from section edges"""
        if not edge_curves:
            return None
        
        # Collect all points
        all_points = []
        for curve in edge_curves:
            all_points.extend(curve.tolist())
        
        if len(all_points) < 3:
            return None
        
        all_points = np.array(all_points)
        
        # Compute convex hull as boundary approximation
        try:
            from scipy.spatial import ConvexHull
            hull = ConvexHull(all_points)
            boundary_points = all_points[hull.vertices]
            # Close the boundary
            boundary_points = np.vstack([boundary_points, boundary_points[0]])
            return boundary_points
        except:
            # Fallback: use bounding box
            xmin, xmax = all_points[:, 0].min(), all_points[:, 0].max()
            ymin, ymax = all_points[:, 1].min(), all_points[:, 1].max()
            return np.array([
                [xmin, ymin], [xmax, ymin], [xmax, ymax], [xmin, ymax], [xmin, ymin]
            ])
    
    def _detect_features(self):
        """Detect holes and other features"""
        print(f"\nDetecting features...")
        
        # Look for small circular patterns in edges
        for edge_points in self.edges:
            if len(edge_points) < 10:
                continue
            
            # Check if closed
            start, end = edge_points[0], edge_points[-1]
            if np.linalg.norm(start - end) > 1.0:
                continue
            
            # Check if circular
            center = np.mean(edge_points, axis=0)
            distances = [np.linalg.norm(p - center) for p in edge_points]
            avg_r = np.mean(distances)
            std_r = np.std(distances)
            
            if std_r < avg_r * 0.05 and 1 < avg_r < 30:
                self.features['holes'].append({
                    'center': center,
                    'radius': avg_r,
                    'diameter': avg_r * 2
                })
        
        # Group holes by size
        self._group_holes_by_size()
        
        print(f"  Detected {len(self.features['holes'])} potential holes")
    
    def _group_holes_by_size(self):
        """Group holes with same diameter for X PLACES callouts"""
        if not self.features['holes']:
            return
        
        diameter_groups = defaultdict(list)
        for hole in self.features['holes']:
            d_key = round(hole['diameter'], 1)
            diameter_groups[d_key].append(hole)
        
        for dia, holes in diameter_groups.items():
            for hole in holes:
                hole['group_count'] = len(holes)
                hole['grouped'] = len(holes) > 1
    
    def project_to_2d(self, points, view='front'):
        """Project 3D points to 2D based on view"""
        points = np.array(points)
        if len(points.shape) == 1:
            points = points.reshape(1, -1)
        
        if points.shape[1] < 3:
            return points[:, :2]
        
        if view == 'front':
            return points[:, [0, 2]]  # X, Z (looking from +Y)
        elif view == 'top':
            return points[:, [0, 1]]  # X, Y (looking from +Z)
        elif view == 'side':
            return points[:, [1, 2]]  # Y, Z (looking from +X)
        elif view == 'back':
            proj = points[:, [0, 2]]
            proj[:, 0] = -proj[:, 0]  # Flip X
            return proj
        elif view == 'isometric':
            return self._isometric_projection(points)
        return points[:, :2]
    
    def _isometric_projection(self, points):
        """Create isometric projection"""
        # Rotation angles for isometric view
        alpha = np.radians(35.264)  # arctan(1/sqrt(2))
        beta = np.radians(45)
        
        # Rotation matrices
        rot_x = np.array([
            [1, 0, 0],
            [0, np.cos(alpha), -np.sin(alpha)],
            [0, np.sin(alpha), np.cos(alpha)]
        ])
        
        rot_y = np.array([
            [np.cos(beta), 0, np.sin(beta)],
            [0, 1, 0],
            [-np.sin(beta), 0, np.cos(beta)]
        ])
        
        transform = rot_x @ rot_y
        transformed = points @ transform.T
        return transformed[:, :2]
    
    def get_section_data(self, section_name):
        """Get section data for drawing"""
        return self.section_cuts.get(section_name, None)
    
    def get_view_bounds(self, view='front'):
        """Get bounds for a specific view"""
        all_proj = self.project_to_2d(self.vertices_3d, view)
        
        return {
            'xmin': all_proj[:, 0].min(),
            'xmax': all_proj[:, 0].max(),
            'ymin': all_proj[:, 1].min(),
            'ymax': all_proj[:, 1].max(),
            'width': all_proj[:, 0].max() - all_proj[:, 0].min(),
            'height': all_proj[:, 1].max() - all_proj[:, 1].min()
        }
    
    def get_coordinate_grid_values(self):
        """Get coordinate grid values matching reference PDF style"""
        # Round to nice numbers
        def round_to_nice(val, step=100):
            return round(val / step) * step
        
        x_min = round_to_nice(self.bbox['xmin'], 100)
        x_max = round_to_nice(self.bbox['xmax'], 100)
        y_min = round_to_nice(self.bbox['ymin'], 50)
        y_max = round_to_nice(self.bbox['ymax'], 50)
        z_min = round_to_nice(self.bbox['zmin'], 100)
        z_max = round_to_nice(self.bbox['zmax'], 100)
        
        return {
            'x_values': list(range(int(x_min), int(x_max) + 100, 100)),
            'y_values': list(range(int(y_min), int(y_max) + 50, 50)),
            'z_values': list(range(int(z_min), int(z_max) + 100, 100))
        }
    
    def get_key_dimensions(self):
        """Get key dimensions for placement"""
        dims = {
            'overall': {
                'width': self.bbox['width'],
                'height': self.bbox['height'],
                'depth': self.bbox['depth']
            },
            'x_positions': self.features['key_x_positions'][:10],  # Top 10
            'y_positions': self.features['key_y_positions'][:10],
            'z_positions': self.features['key_z_positions'][:10],
            'holes': []
        }
        
        # Add hole dimensions
        seen_diameters = set()
        for hole in self.features['holes']:
            d = round(hole['diameter'], 1)
            if d not in seen_diameters:
                seen_diameters.add(d)
                dims['holes'].append({
                    'diameter': d,
                    'count': hole.get('group_count', 1)
                })
        
        return dims