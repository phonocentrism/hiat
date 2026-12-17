import bpy, sys
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    bb = [o.matrix_world @ v.co for v in me.vertices]
    mn = [round(min(p[i] for p in bb), 3) for i in range(3)]; mx = [round(max(p[i] for p in bb), 3) for i in range(3)]
    counts = {}
    for p in me.polygons: counts[p.material_index] = counts.get(p.material_index, 0) + 1
    print("OBJ", o.name, len(me.vertices), [m.name for m in me.materials], counts, mn, mx, flush=True)
