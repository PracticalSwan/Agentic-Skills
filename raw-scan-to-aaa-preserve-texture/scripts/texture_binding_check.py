"""Read-only preservation verifier for Blender scan meshes.

Use `capture_preservation_baseline()` BEFORE editing, then pass that baseline to
`compare_texture_bindings()` after cleanup. The checker validates protected Base
Color image identity, source-file/sample fingerprints, UV mapping, material-slot
bindings, per-face material assignments, active/render UV state, and topology.
It never modifies Blender data.
"""

import bpy
import hashlib
import math
import os
import struct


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


def _sha256_file(path):
    if not path or not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _sample_image_fingerprint(img, samples=256):
    """Small deterministic in-memory pixel fingerprint; external file SHA-256 remains stronger."""
    total_pixels = int(img.size[0]) * int(img.size[1])
    if total_pixels <= 0:
        return None
    n = min(samples, total_pixels)
    h = hashlib.sha256()
    # Sample pixel centers evenly across the linear pixel array.
    for j in range(n):
        pix = int(round(j * (total_pixels - 1) / max(1, n - 1)))
        base = pix * 4
        for k in range(4):
            try:
                v = float(img.pixels[base + k])
            except Exception:
                v = 0.0
            h.update(struct.pack('<f', v))
    return h.hexdigest()


def _node_reaches_principled_base_color(node):
    nt = node.id_data
    queue = list(node.outputs)
    visited = set()
    while queue:
        out_socket = queue.pop(0)
        key = out_socket.as_pointer()
        if key in visited:
            continue
        visited.add(key)
        for link in nt.links:
            if link.from_socket != out_socket:
                continue
            target = link.to_node
            if target.type == 'BSDF_PRINCIPLED' and link.to_socket.name == 'Base Color':
                return True
            queue.extend(list(target.outputs))
    return False


def _image_binding_records(obj):
    found = []
    for slot_index, mat in enumerate(obj.data.materials):
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image:
                img = node.image
                path = bpy.path.abspath(img.filepath) if img.filepath else ''
                found.append({
                    'material': mat.name,
                    'material_pointer': mat.as_pointer(),
                    'slot': slot_index,
                    'node': node.name,
                    'image': img.name,
                    'image_pointer': img.as_pointer(),
                    'filepath': path,
                    'size': list(img.size),
                    'source': img.source,
                    'is_dirty': bool(getattr(img, 'is_dirty', False)),
                    'external_sha256': _sha256_file(path) if img.source == 'FILE' else None,
                    'sample_fingerprint': _sample_image_fingerprint(img),
                    'feeds_principled_base_color': _node_reaches_principled_base_color(node),
                })
    return found


def _topology_signature(obj):
    me = obj.data
    edges = sorted(tuple(sorted(e.vertices)) for e in me.edges)
    faces = sorted(tuple(sorted(p.vertices)) for p in me.polygons)
    h = hashlib.sha256()
    for e in edges:
        h.update(('e:' + ','.join(map(str, e)) + ';').encode())
    for f in faces:
        h.update(('f:' + ','.join(map(str, f)) + ';').encode())
    return {'verts': len(me.vertices), 'edges': len(me.edges), 'polygons': len(me.polygons), 'sha256': h.hexdigest()}


def _face_records(obj, uv_layer_name=None):
    """Map face connectivity to material/UV corner records, insensitive to face order/winding."""
    me = obj.data
    uv = me.uv_layers.get(uv_layer_name) if uv_layer_name else None
    buckets = {}
    for p in me.polygons:
        face_key = tuple(sorted(p.vertices))
        corners = []
        if uv:
            for li in p.loop_indices:
                loop = me.loops[li]
                co = uv.data[li].uv
                corners.append((int(loop.vertex_index), round(float(co.x), 10), round(float(co.y), 10)))
            corners.sort()
        rec = (int(p.material_index), tuple(corners))
        buckets.setdefault(face_key, []).append(rec)
    for key in buckets:
        buckets[key].sort(key=str)
    return buckets


def _topology_equal(a, b):
    sa, sb = _topology_signature(a), _topology_signature(b)
    return sa == sb, None if sa == sb else {'source': sa, 'cleaned': sb}


def _uv_mapping_comparison(src, dst, layer_name, tolerance):
    su = src.data.uv_layers.get(layer_name); du = dst.data.uv_layers.get(layer_name)
    if not su or not du:
        return {'available': False, 'reason': 'layer missing', 'within_tolerance': False}
    a = _face_records(src, layer_name); b = _face_records(dst, layer_name)
    if set(a) != set(b):
        return {'available': False, 'reason': 'face connectivity differs', 'within_tolerance': False}
    deltas = []; mismatch_examples = []
    for face_key in sorted(a):
        ra, rb = a[face_key], b[face_key]
        if len(ra) != len(rb):
            return {'available': False, 'reason': 'duplicate face counts differ', 'within_tolerance': False}
        # Match duplicate faces by sorted corner records; material is ignored for UV delta here.
        auv = sorted([r[1] for r in ra], key=str); buv = sorted([r[1] for r in rb], key=str)
        for ca, cb in zip(auv, buv):
            if len(ca) != len(cb):
                return {'available': False, 'reason': 'corner counts differ', 'within_tolerance': False}
            for xa, xb in zip(ca, cb):
                if xa[0] != xb[0]:
                    return {'available': False, 'reason': 'corner vertex identity differs', 'within_tolerance': False}
                d = math.hypot(xa[1] - xb[1], xa[2] - xb[2]); deltas.append(d)
                if d > tolerance and len(mismatch_examples) < 20:
                    mismatch_examples.append({'face_vertices': face_key, 'vertex': xa[0], 'delta': d, 'source_uv': [xa[1], xa[2]], 'cleaned_uv': [xb[1], xb[2]]})
    return {
        'available': True, 'corners': len(deltas),
        'mean_delta': sum(deltas)/len(deltas) if deltas else 0.0,
        'p95_delta': _percentile(deltas, .95), 'max_delta': max(deltas) if deltas else 0.0,
        'mismatch_count': sum(1 for d in deltas if d > tolerance),
        'first_mismatches': mismatch_examples,
        'within_tolerance': all(d <= tolerance for d in deltas),
    }


def _material_assignment_comparison(src, dst):
    a = _face_records(src, None); b = _face_records(dst, None)
    if set(a) != set(b):
        return {'available': False, 'reason': 'face connectivity differs', 'preserved': False}
    mismatches=[]; count=0
    for face_key in sorted(a):
        am=sorted(r[0] for r in a[face_key]); bm=sorted(r[0] for r in b[face_key])
        if am != bm:
            count += 1
            if len(mismatches)<20: mismatches.append({'face_vertices':face_key,'source_indices':am,'cleaned_indices':bm})
    return {'available':True,'preserved':count==0,'mismatch_face_groups':count,'first_mismatches':mismatches}


def _hash_face_records(records):
    h = hashlib.sha256()
    for face_key in sorted(records):
        h.update(('face:' + ','.join(map(str, face_key)) + '|').encode())
        for rec in records[face_key]:
            h.update(('mat:' + str(rec[0]) + '|').encode())
            for corner in rec[1]:
                h.update(('uv:' + str(corner[0]) + ':' + format(corner[1], '.10f') + ':' + format(corner[2], '.10f') + '|').encode())
    return h.hexdigest()


def _protected_slot_binding_signature(obj):
    by_slot={}
    for r in _image_binding_records(obj):
        if not r['feeds_principled_base_color']:
            continue
        by_slot.setdefault(r['slot'], []).append((r['image_pointer'], r['image'], r['filepath'], tuple(r['size'])))
    return {k: sorted(v, key=str) for k,v in by_slot.items()}


def capture_preservation_baseline(source_name):
    """Return a JSON-serializable pre-edit fingerprint for the protected source."""
    src = bpy.data.objects.get(source_name)
    if not src or src.type != 'MESH':
        return {'ok': False, 'error': 'source mesh not found'}
    bindings = _image_binding_records(src)
    return {
        'ok': True,
        'source_name': source_name,
        'topology': _topology_signature(src),
        'uv_fingerprints': {u.name: _hash_face_records(_face_records(src, u.name)) for u in src.data.uv_layers},
        'uv_layer_names': [u.name for u in src.data.uv_layers],
        'active_uv': src.data.uv_layers.active.name if src.data.uv_layers.active else None,
        'render_uv': next((u.name for u in src.data.uv_layers if u.active_render), None),
        'material_assignment_sha256': _hash_face_records(_face_records(src, None)),
        'protected_slot_bindings': _protected_slot_binding_signature(src),
        'base_color_images': [r for r in bindings if r['feeds_principled_base_color']],
    }


def _source_matches_baseline(src, baseline, uv_tolerance):
    issues = []
    if _topology_signature(src) != baseline.get('topology'):
        issues.append('source topology changed after baseline')
    if (src.data.uv_layers.active.name if src.data.uv_layers.active else None) != baseline.get('active_uv'):
        issues.append('source active UV changed')
    if next((u.name for u in src.data.uv_layers if u.active_render), None) != baseline.get('render_uv'):
        issues.append('source render UV changed')
    current_names = [u.name for u in src.data.uv_layers]
    if current_names != baseline.get('uv_layer_names', current_names):
        issues.append('source UV layer list/order changed')
    for name, old_hash in baseline.get('uv_fingerprints', {}).items():
        if not src.data.uv_layers.get(name):
            issues.append(f'source UV layer removed: {name}')
            continue
        if _hash_face_records(_face_records(src, name)) != old_hash:
            issues.append(f'source UV mapping changed: {name}')
    if _hash_face_records(_face_records(src, None)) != baseline.get('material_assignment_sha256'):
        issues.append('source material assignments changed')
    if _protected_slot_binding_signature(src) != baseline.get('protected_slot_bindings'):
        issues.append('source protected material/image slot bindings changed')
    cur_images = {(r['image_pointer'], r['image'], r['filepath']): r for r in _image_binding_records(src) if r['feeds_principled_base_color']}
    for old in baseline.get('base_color_images', []):
        key = (old['image_pointer'], old['image'], old['filepath'])
        cur = cur_images.get(key)
        if not cur:
            issues.append(f"source Base Color image binding missing: {old['image']}")
            continue
        if old.get('external_sha256') and cur.get('external_sha256') != old.get('external_sha256'):
            issues.append(f"source image file changed: {old['image']}")
        if cur.get('sample_fingerprint') != old.get('sample_fingerprint'):
            issues.append(f"source image pixels changed in memory: {old['image']}")
        if not old.get('is_dirty', False) and cur.get('is_dirty', False):
            issues.append(f"source image became dirty/edited in memory: {old['image']}")
    return issues


def compare_texture_bindings(source_name, cleaned_name, uv_tolerance=1e-7, require_same_topology=True, baseline=None):
    src=bpy.data.objects.get(source_name); dst=bpy.data.objects.get(cleaned_name)
    if not src or not dst: return {'ok':False,'error':'source or cleaned object not found'}
    if src.type!='MESH' or dst.type!='MESH': return {'ok':False,'error':'both objects must be meshes'}
    topo_equal, topo_diff=_topology_equal(src,dst)
    src_bind=_image_binding_records(src); dst_bind=_image_binding_records(dst)
    src_keys={(r['image_pointer'],r['image'],r['filepath'],tuple(r['size'])) for r in src_bind if r['feeds_principled_base_color']}
    dst_keys={(r['image_pointer'],r['image'],r['filepath'],tuple(r['size'])) for r in dst_bind if r['feeds_principled_base_color']}
    missing=sorted(src_keys-dst_keys,key=str)
    src_uv=[u.name for u in src.data.uv_layers]; dst_uv=[u.name for u in dst.data.uv_layers]
    missing_uv=sorted(set(src_uv)-set(dst_uv))
    uv_reports={}; uv_ok=True
    if topo_equal:
        for name in src_uv:
            rep=_uv_mapping_comparison(src,dst,name,uv_tolerance); uv_reports[name]=rep
            if not rep.get('within_tolerance',False): uv_ok=False
    elif require_same_topology: uv_ok=False
    mat_rep=_material_assignment_comparison(src,dst) if topo_equal else {'available':False,'preserved':not require_same_topology,'reason':'topology differs'}
    slot_ok=_protected_slot_binding_signature(src)==_protected_slot_binding_signature(dst)
    active_ok=(src.data.uv_layers.active.name if src.data.uv_layers.active else None)==(dst.data.uv_layers.active.name if dst.data.uv_layers.active else None)
    sr=next((u.name for u in src.data.uv_layers if u.active_render),None); dr=next((u.name for u in dst.data.uv_layers if u.active_render),None); render_ok=sr==dr
    baseline_issues=_source_matches_baseline(src,baseline,uv_tolerance) if baseline else []
    ok=(not missing and not missing_uv and uv_ok and mat_rep.get('preserved',False) and slot_ok and active_ok and render_ok and (topo_equal or not require_same_topology) and not baseline_issues)
    return {
        'ok':ok,'topology_equal':topo_equal,'topology_difference':topo_diff,'require_same_topology':require_same_topology,
        'baseline_checked':baseline is not None,'source_baseline_issues':baseline_issues,
        'missing_source_base_color_bindings':[list(x) for x in missing],
        'protected_slot_bindings_preserved':slot_ok,
        'source_uv_layers':src_uv,'cleaned_uv_layers':dst_uv,'missing_source_uv_layers':missing_uv,
        'uv_coordinate_reports':uv_reports,'uv_coordinates_preserved':uv_ok,
        'material_assignment_report':mat_rep,'material_indices_preserved':bool(mat_rep.get('preserved',False)),
        'active_uv_preserved':active_ok,'render_uv_preserved':render_ok,
        'source_base_color_bindings':[r for r in src_bind if r['feeds_principled_base_color']],
        'cleaned_base_color_bindings':[r for r in dst_bind if r['feeds_principled_base_color']],
    }

if __name__=='__main__':
    result={'ok':False,'error':'Call capture_preservation_baseline() before editing and compare_texture_bindings() after cleanup.'}
