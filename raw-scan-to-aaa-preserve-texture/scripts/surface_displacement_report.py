"""Read-only displacement comparison for same-topology Blender meshes.

Rejects same-vertex-count meshes whose connectivity/order changed, and reports
boundary displacement separately because scan borders are especially fragile.
"""

import bpy
import bmesh
import math


def _percentile(values, q):
    if not values:
        return 0.0
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    p = (len(s) - 1) * q
    lo = int(math.floor(p)); hi = int(math.ceil(p))
    if lo == hi:
        return s[lo]
    t = p - lo
    return s[lo] * (1.0 - t) + s[hi] * t


def _topology_equal(a, b):
    ma, mb = a.data, b.data
    if (len(ma.vertices), len(ma.edges), len(ma.polygons)) != (len(mb.vertices), len(mb.edges), len(mb.polygons)):
        return False, 'mesh element counts differ'
    edges_a = sorted(tuple(sorted(e.vertices)) for e in ma.edges)
    edges_b = sorted(tuple(sorted(e.vertices)) for e in mb.edges)
    if edges_a != edges_b:
        return False, 'edge connectivity differs'
    faces_a = sorted(tuple(sorted(p.vertices)) for p in ma.polygons)
    faces_b = sorted(tuple(sorted(p.vertices)) for p in mb.polygons)
    if faces_a != faces_b:
        return False, 'face connectivity differs'
    return True, None


def _boundary_vertex_indices(obj):
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    ids = {v.index for e in bm.edges if e.is_boundary for v in e.verts}
    bm.free()
    return ids


def _stats(values):
    if not values:
        return {'count': 0, 'mean_m': 0.0, 'rms_m': 0.0, 'p95_m': 0.0, 'p99_m': 0.0, 'max_m': 0.0}
    return {
        'count': len(values),
        'mean_m': sum(values) / len(values),
        'rms_m': math.sqrt(sum(v*v for v in values) / len(values)),
        'p95_m': _percentile(values, 0.95),
        'p99_m': _percentile(values, 0.99),
        'max_m': max(values),
    }


def compare_same_topology(source_name, cleaned_name, top_n=10):
    src = bpy.data.objects.get(source_name); dst = bpy.data.objects.get(cleaned_name)
    if not src or not dst:
        return {'ok': False, 'error': 'source or cleaned object not found'}
    if src.type != 'MESH' or dst.type != 'MESH':
        return {'ok': False, 'error': 'both objects must be meshes'}
    same, reason = _topology_equal(src, dst)
    if not same:
        return {'ok': False, 'error': 'same-index displacement is invalid because topology/order changed', 'topology_difference': reason}

    boundary = _boundary_vertex_indices(src)
    records = []
    src_mw, dst_mw = src.matrix_world, dst.matrix_world
    for i, (sv, dv) in enumerate(zip(src.data.vertices, dst.data.vertices)):
        d = ((dst_mw @ dv.co) - (src_mw @ sv.co)).length
        records.append((i, d, i in boundary))
    values = [r[1] for r in records]
    bvals = [r[1] for r in records if r[2]]
    ivals = [r[1] for r in records if not r[2]]
    outliers = sorted(records, key=lambda x: x[1], reverse=True)[:max(0, int(top_n))]
    diag = src.dimensions.length if hasattr(src.dimensions, 'length') else math.sqrt(sum(v*v for v in src.dimensions))
    overall = _stats(values)
    return {
        'ok': True,
        'topology_equal': True,
        'vertices': len(values),
        'overall': overall,
        'boundary': _stats(bvals),
        'interior': _stats(ivals),
        'max_fraction_of_source_bbox_diagonal': (overall['max_m'] / diag if diag else 0.0),
        'mean_fraction_of_source_bbox_diagonal': (overall['mean_m'] / diag if diag else 0.0),
        'top_outliers': [{'vertex': i, 'displacement_m': d, 'is_boundary': is_b} for i, d, is_b in outliers],
        'source_dimensions_m': list(src.dimensions),
        'cleaned_dimensions_m': list(dst.dimensions),
        'dimension_delta_m': [dst.dimensions[i] - src.dimensions[i] for i in range(3)],
        'source_transform': {'location': list(src.location), 'rotation_euler': list(src.rotation_euler), 'scale': list(src.scale)},
        'cleaned_transform': {'location': list(dst.location), 'rotation_euler': list(dst.rotation_euler), 'scale': list(dst.scale)},
    }


if __name__ == '__main__':
    result = {'ok': False, 'error': 'Call compare_same_topology(source_name, cleaned_name) explicitly.'}
