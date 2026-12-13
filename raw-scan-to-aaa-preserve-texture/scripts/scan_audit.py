"""Read-only Blender raw-scan audit utility."""
import bpy
import bmesh
import os
from collections import Counter


def _connected_components(bm):
    bm.verts.ensure_lookup_table(); visited=set(); sizes=[]
    for v in bm.verts:
        if v.index in visited: continue
        stack=[v]; n=0
        while stack:
            cur=stack.pop()
            if cur.index in visited: continue
            visited.add(cur.index); n+=1
            for e in cur.link_edges:
                other=e.other_vert(cur)
                if other.index not in visited: stack.append(other)
        sizes.append(n)
    return sorted(sizes, reverse=True)


def _feeds_base_color(node):
    nt=node.id_data; queue=list(node.outputs); seen=set()
    while queue:
        s=queue.pop(0)
        if s.as_pointer() in seen: continue
        seen.add(s.as_pointer())
        for link in nt.links:
            if link.from_socket != s: continue
            if link.to_node.type == 'BSDF_PRINCIPLED' and link.to_socket.name == 'Base Color': return True
            queue.extend(list(link.to_node.outputs))
    return False


def audit_object(name):
    obj=bpy.data.objects.get(name)
    if obj is None: return {'ok':False,'error':f'Object not found: {name}'}
    if obj.type!='MESH': return {'ok':False,'error':f'Object is not MESH: {name}'}
    me=obj.data; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    comps=_connected_components(bm)
    base_tris=sum(max(1,len(f.verts)-2) for f in bm.faces)
    stats={
        'verts':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'base_triangles':base_tris,
        'components':len(comps),'largest_component_verts':comps[0] if comps else 0,'smallest_component_verts':comps[-1] if comps else 0,
        'largest_component_sizes':comps[:20],
        'boundary_edges':sum(1 for e in bm.edges if e.is_boundary),'nonmanifold_edges':sum(1 for e in bm.edges if not e.is_manifold),
        'loose_vertices':sum(1 for v in bm.verts if not v.link_edges),'loose_edges':sum(1 for e in bm.edges if not e.link_faces),
        'zero_area_faces':sum(1 for f in bm.faces if f.calc_area() <= 1e-12),
    }; bm.free()
    # evaluated tris with modifiers, read-only depsgraph evaluation
    try:
        dg=bpy.context.evaluated_depsgraph_get(); ev=obj.evaluated_get(dg); ev_me=ev.to_mesh();
        stats['evaluated_triangles']=sum(max(1,len(p.vertices)-2) for p in ev_me.polygons); ev.to_mesh_clear()
    except Exception as exc:
        stats['evaluated_triangles']=None; stats['evaluated_triangle_error']=str(exc)
    uv_layers=[]
    for uv in me.uv_layers:
        uv_layers.append({'name':uv.name,'loops':len(uv.data),'active':uv==me.uv_layers.active,'active_render':bool(uv.active_render)})
    images=[]; mats=[]
    for slot,mat in enumerate(me.materials):
        if not mat: continue
        mats.append({'slot':slot,'name':mat.name})
        if mat.use_nodes and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type=='TEX_IMAGE' and node.image:
                    img=node.image; path=bpy.path.abspath(img.filepath) if img.filepath else ''
                    images.append({'slot':slot,'material':mat.name,'node':node.name,'image':img.name,'size':list(img.size),'source':img.source,'filepath':path,'file_exists':(os.path.exists(path) if path and img.source=='FILE' else None),'feeds_principled_base_color':_feeds_base_color(node)})
    counts=Counter(p.material_index for p in me.polygons)
    invalid_mat_indices=[i for i in counts if i<0 or i>=len(me.materials)]
    return {
        'ok':True,'object':name,'data':me.name,
        'location':list(obj.location),'rotation_euler':list(obj.rotation_euler),'scale':list(obj.scale),'dimensions':list(obj.dimensions),
        'mesh':stats,'uv_layers':uv_layers,'materials':mats,'polygon_material_counts':dict(counts),'invalid_material_indices':invalid_mat_indices,
        'images':images,'base_color_image_count':sum(1 for x in images if x['feeds_principled_base_color']),
        'modifiers':[{'name':m.name,'type':m.type,'show_viewport':m.show_viewport,'show_render':m.show_render} for m in obj.modifiers],
        'collections':[c.name for c in obj.users_collection],
    }

if __name__=='__main__':
    active=bpy.context.active_object
    result=audit_object(active.name) if active and active.type=='MESH' else {'ok':False,'error':'No active mesh object'}
