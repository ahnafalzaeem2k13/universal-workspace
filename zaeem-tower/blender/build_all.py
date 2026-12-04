#!/usr/bin/env python3
"""Deterministic, staged Blender build for ZAEEM TOWER.

Run with:
  blender -b --python zaeem-tower/blender/build_all.py

Outputs are written to ZAEEEM_TOWER_OUT (or /content/zaeem_tower/rebuild/output).
"""
import bpy, math, os, json
from mathutils import Vector
from collections import defaultdict

ROOT = os.path.abspath(os.path.dirname(__file__))
OUT = os.environ.get("ZAEEM_TOWER_OUT", "/content/zaeem_tower/rebuild/output")
CHECKPOINTS = os.path.join(OUT, "checkpoints")
RENDERS = os.path.join(OUT, "renders")
BLEND = os.path.join(OUT, "zaeem_tower.blend")
GLB = os.path.join(OUT, "zaeem_tower.glb")
os.makedirs(CHECKPOINTS, exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)

# Start from a genuinely clean scene. Re-running this script is deterministic.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

SCENE = bpy.context.scene
SCENE.render.engine = "BLENDER_EEVEE"
SCENE.render.resolution_x = 1280
SCENE.render.resolution_y = 1100
SCENE.render.resolution_percentage = 100
SCENE.render.image_settings.file_format = "PNG"
SCENE.render.image_settings.color_mode = "RGBA"
SCENE.render.film_transparent = False
SCENE.view_settings.view_transform = "AgX"
SCENE.view_settings.look = "AgX - Medium High Contrast"
if hasattr(SCENE, "eevee"):
    SCENE.eevee.taa_render_samples = 48
    if hasattr(SCENE.eevee, "use_gtao"):
        SCENE.eevee.use_gtao = True
        SCENE.eevee.gtao_distance = 3.0
        SCENE.eevee.gtao_factor = 1.18

# Collections keep editable source, exported asset, and presentation separate.
def collection(name):
    c = bpy.data.collections.new(name)
    SCENE.collection.children.link(c)
    return c

EXPORT = collection("ZAEEM TOWER | GLB ASSET")
PRESENTATION = collection("STUDIO | CAMERAS AND LIGHTS")

def make_mat(name, color, metallic=0.0, roughness=0.35, emission=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if emission and "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (*emission, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.35
    return m

M = {
    "glass_blue": make_mat("01 | Ocean-blue low-E glazing", (0.018, 0.095, 0.18), 0.38, 0.22),
    "glass_silver": make_mat("02 | Silver-blue vision glass", (0.095, 0.25, 0.34), 0.26, 0.27),
    "glass_deep": make_mat("03 | Deep shadow glazing", (0.025, 0.085, 0.13), 0.48, 0.2),
    "champagne": make_mat("04 | Brushed champagne titanium", (0.58, 0.39, 0.19), 0.82, 0.24),
    "silver": make_mat("05 | Satin architectural aluminium", (0.58, 0.67, 0.69), 0.78, 0.26),
    "stone": make_mat("06 | Warm ivory limestone", (0.65, 0.66, 0.61), 0.12, 0.48),
    "concrete": make_mat("07 | Pale architectural concrete", (0.43, 0.49, 0.49), 0.08, 0.63),
    "graphite": make_mat("08 | Graphite shadow metal", (0.055, 0.09, 0.115), 0.58, 0.29),
    "warm": make_mat("09 | Warm illuminated interior", (0.95, 0.57, 0.25), 0.12, 0.28, (0.9, 0.28, 0.08)),
    "green": make_mat("10 | Landscape evergreen", (0.075, 0.22, 0.12), 0.0, 0.82),
    "green_light": make_mat("11 | Fresh planted foliage", (0.2, 0.39, 0.21), 0.0, 0.78),
    "trunk": make_mat("12 | Natural timber", (0.22, 0.13, 0.075), 0.0, 0.8),
    "water": make_mat("13 | Deep turquoise reflecting water", (0.025, 0.16, 0.21), 0.5, 0.12),
    "road": make_mat("14 | Charcoal roadway", (0.11, 0.14, 0.15), 0.05, 0.88),
    "paving": make_mat("15 | Pearl granite paving", (0.72, 0.75, 0.72), 0.12, 0.38),
    "paving_alt": make_mat("16 | Cool grey paving", (0.49, 0.56, 0.57), 0.16, 0.4),
    "white": make_mat("17 | Warm white signage", (0.88, 0.82, 0.65), 0.45, 0.22),
    "car": make_mat("18 | Satin silver vehicles", (0.48, 0.58, 0.62), 0.72, 0.2),
    "rubber": make_mat("19 | Tyre rubber", (0.018, 0.024, 0.027), 0.0, 0.86),
    "human": make_mat("20 | Pedestrian silhouettes", (0.13, 0.19, 0.22), 0.05, 0.58),
}

class MeshBatch:
    """Direct mesh generation, grouped by material; no bpy.ops in detail loops."""
    def __init__(self, label):
        self.label = label
        self.data = defaultdict(lambda: ([], []))

    def _append(self, mat, verts, faces):
        vs, fs = self.data[mat]
        offset = len(vs)
        vs.extend(verts)
        fs.extend([tuple(offset + i for i in f) for f in faces])

    def box(self, center, size, mat):
        x, y, z = center
        sx, sy, sz = (v * 0.5 for v in size)
        verts = [
            (x-sx,y-sy,z-sz),(x+sx,y-sy,z-sz),(x+sx,y+sy,z-sz),(x-sx,y+sy,z-sz),
            (x-sx,y-sy,z+sz),(x+sx,y-sy,z+sz),(x+sx,y+sy,z+sz),(x-sx,y+sy,z+sz),
        ]
        faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self._append(mat, verts, faces)

    def cylinder(self, a, b, radius, mat, segments=10, radius2=None):
        a, b = Vector(a), Vector(b)
        axis = b - a
        length = axis.length
        if length < 1e-5:
            return
        axis.normalize()
        ref = Vector((0,0,1)) if abs(axis.z) < 0.88 else Vector((1,0,0))
        u = axis.cross(ref).normalized()
        v = axis.cross(u).normalized()
        r2 = radius if radius2 is None else radius2
        verts = []
        for point, r in ((a, radius), (b, r2)):
            for i in range(segments):
                ang = math.tau * i / segments
                p = point + r * (math.cos(ang)*u + math.sin(ang)*v)
                verts.append(tuple(p))
        faces = [tuple(range(segments-1,-1,-1)), tuple(range(segments,2*segments))]
        for i in range(segments):
            j = (i+1) % segments
            faces.append((i,j,j+segments,i+segments))
        self._append(mat, verts, faces)

    def sphere(self, center, radius, mat, segments=10, rings=6):
        cx, cy, cz = center
        verts = [(cx, cy, cz + radius)]
        for j in range(1, rings):
            theta = math.pi*j/rings
            for i in range(segments):
                phi = math.tau*i/segments
                verts.append((cx+radius*math.sin(theta)*math.cos(phi),
                              cy+radius*math.sin(theta)*math.sin(phi),
                              cz+radius*math.cos(theta)))
        bottom = len(verts)
        verts.append((cx,cy,cz-radius))
        faces = []
        for i in range(segments):
            faces.append((0,1+i,1+(i+1)%segments))
        for j in range(rings-2):
            start = 1+j*segments
            nxt = start+segments
            for i in range(segments):
                k=(i+1)%segments
                faces.append((start+i,nxt+i,nxt+k,start+k))
        last = 1+(rings-2)*segments
        for i in range(segments):
            faces.append((last+i,bottom,last+(i+1)%segments))
        self._append(mat, verts, faces)

    def flush(self):
        created = []
        for mat_name, (verts, faces) in self.data.items():
            if not faces:
                continue
            mesh = bpy.data.meshes.new(f"{self.label} | {mat_name}")
            mesh.from_pydata(verts, [], faces)
            mesh.materials.append(M[mat_name])
            mesh.update()
            obj = bpy.data.objects.new(f"{self.label} | {mat_name}", mesh)
            EXPORT.objects.link(obj)
            created.append(obj)
        print(f"STAGE {self.label}: {len(created)} material-batched meshes")
        return created

def save_checkpoint(label):
    path = os.path.join(CHECKPOINTS, label + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("CHECKPOINT:", path)

# ---- STAGE 01: foundation, podium, arrival hall -----------------------------
def stage_01_foundation():
    b = MeshBatch("01 FOUNDATION")
    # Site plinth, arrival plaza and subtle road apron.
    b.box((0,0,0.35),(64,56,0.7),"paving")
    b.box((0,-25,0.76),(50,5,0.12),"paving_alt")
    b.box((0,-28.1,0.2),(62,2.4,0.28),"road")
    # Low stone base, separated structural cores, and open public lobby.
    b.box((0,0,1.35),(30,24,2.0),"stone")
    for x in (-11.7,11.7):
        for y in (-8.7,8.7):
            b.box((x,y,3.25),(2.2,2.2,4.0),"stone")
    for x in (-8.5,8.5):
        b.box((x,1.0,3.25),(2.5,7.0,4.0),"concrete")
    b.box((0,0,5.7),(27.8,21.5,0.42),"concrete")
    # Transparent ground-level lobby: four faces of clear glazing.
    b.box((0,-12.12,3.05),(25.2,0.22,4.35),"glass_silver")
    b.box((0,12.12,3.05),(25.2,0.22,4.35),"glass_blue")
    b.box((-14.9,0,3.05),(0.22,22.6,4.35),"glass_blue")
    b.box((14.9,0,3.05),(0.22,22.6,4.35),"glass_silver")
    # Deep graphite base reveals and warm luminous entrance portal.
    b.box((0,-12.27,1.0),(8.0,0.22,0.35),"graphite")
    b.box((0,-12.31,3.0),(4.5,0.16,3.6),"warm")
    b.box((0,-12.43,3.0),(5.0,0.12,3.9),"champagne")
    b.box((0,-12.52,3.0),(4.2,0.08,3.2),"warm")
    # Podium vertical fins and horizontal belt lines.
    for x in [i*1.65 for i in range(-8,9)]:
        b.box((x,-12.31,3.0),(0.12,0.32,4.6),"champagne")
        b.box((x,12.31,3.0),(0.1,0.26,4.5),"silver")
    for z in (1.05,2.45,3.85,5.15):
        b.box((0,-12.34,z),(30.1,0.18,0.12),"silver")
    # Floating entrance canopy and slender supports.
    b.box((0,-14.2,5.65),(27.5,4.2,0.55),"champagne")
    b.box((0,-14.2,5.96),(25.8,3.7,0.11),"white")
    for x in (-12,-8,-4,0,4,8,12):
        b.box((x,-14.7,3.0),(0.16,0.18,5.4),"silver")
    # Rooftop podium garden terraces.
    b.box((0,0,6.05),(26.2,20.2,0.35),"paving_alt")
    for x in (-10,-5,0,5,10):
        b.box((x,7.6,6.35),(3.8,3.1,0.55),"stone")
        b.box((x,7.6,6.67),(3.1,2.4,0.12),"green")
    b.flush()
    save_checkpoint("01_foundation")

# ---- STAGE 02: paired tapered tower blades and curtain wall -----------------
def stage_02_tower_massing():
    b = MeshBatch("02 TOWER")
    z0, floor_h = 7.2, 3.15
    wings = [(-5.55,40,"A"),(5.55,38,"B")]
    for side, floors, tag in wings:
        for i in range(floors):
            t=i/max(1,floors-1)
            w=9.0-2.1*t
            d=8.2-1.2*t
            cx=side + (0.82 if side < 0 else -0.72)*math.sin(t*math.pi)
            cy=0.20*math.sin(t*math.pi*1.7)
            z=z0+i*floor_h
            # Slim floor plates remain visible as shadow-line reveals.
            b.box((cx,cy,z+0.04),(w+0.42,d+0.42,0.12),"graphite")
            # Main four glazed faces. Each storey is individually articulated.
            tint = "glass_silver" if (i+ (0 if tag=="A" else 2))%5 in (0,1) else "glass_blue"
            if i%9==5:
                tint="glass_deep"
            b.box((cx,cy-d/2-0.075,z+floor_h*0.53),(w,0.16,floor_h*0.82),tint)
            b.box((cx,cy+d/2+0.075,z+floor_h*0.53),(w,0.16,floor_h*0.82),"glass_blue")
            b.box((cx-w/2-0.075,cy,z+floor_h*0.53),(0.16,d,floor_h*0.82),"glass_blue")
            b.box((cx+w/2+0.075,cy,z+floor_h*0.53),(0.16,d,floor_h*0.82),"glass_silver")
            # Fine vertical mullions on the hero-facing side.
            for j in range(7):
                xx=cx-w/2+j*w/6
                b.box((xx,cy-d/2-0.19,z+floor_h*0.52),(0.075,0.13,floor_h*0.82),"silver" if j%2 else "champagne")
            # Continuous corner piers, with a brighter vertical rhythm.
            for sx in (-1,1):
                for sy in (-1,1):
                    b.box((cx+sx*w/2,cy+sy*d/2,z+floor_h/2),(0.22,0.22,floor_h*1.03),"champagne")
            # Horizontal floor-line blades on front and rear.
            b.box((cx,cy-d/2-0.22,z+0.12),(w+0.16,0.12,0.09),"silver")
            b.box((cx,cy+d/2+0.22,z+0.12),(w+0.16,0.12,0.09),"silver")
            # Delicate lit office bands in selected storeys.
            if i%4==1:
                b.box((cx,cy-d/2-0.165,z+floor_h*0.23),(w*0.64,0.035,0.1),"warm")
        # Outer edge crown / roof garden lip.
        top=z0+floors*floor_h
        tw,td=9.0-2.1,8.2-1.2
        b.box((side,0,top+0.08),(tw+0.55,td+0.55,0.22),"champagne")
        b.box((side,0,top+0.22),(tw-0.7,td-0.7,0.10),"green")
        # Sculptural full-height champagne fins give each tapered blade a recognisable edge.
        for fin_x in (-3.15,3.15):
            b.box((side+fin_x,-4.48,z0+floors*floor_h*0.5),
                  (0.30,0.34,floors*floor_h*0.98),"champagne")
        # Outer recessed graphite reveal creates depth in side elevation.
        b.box((side+(-4.42 if side<0 else 4.42),0,z0+floors*floor_h*0.5),
              (0.16,0.20,floors*floor_h*0.94),"graphite")
    b.flush()
    save_checkpoint("02_tower_massing")

# ---- STAGE 03: sky gardens, skybridges, sculptural crown ---------------------
def stage_03_crown_and_gardens():
    b = MeshBatch("03 CROWN AND SKY GARDENS")
    z0,fh=7.2,3.15
    centers=[-5.55,5.55]
    # Three elevated garden breaks; the central bridges become visible from the hero angle.
    for floor in (11,23,34):
        z=z0+floor*fh
        b.box((0,0,z),(12.6,5.4,0.34),"champagne")
        b.box((0,0,z+0.2),(11.8,4.8,0.12),"paving")
        # Glass bridge enclosure and bright roof lantern.
        b.box((0,-0.2,z+1.25),(11.6,0.16,1.7),"glass_silver")
        b.box((0,2.3,z+1.25),(11.6,0.16,1.7),"glass_blue")
        b.box((0,0.95,z+2.15),(11.9,5.0,0.14),"silver")
        for x in (-5.2,5.2):
            b.box((x,-0.2,z+0.55),(0.14,0.18,1.1),"champagne")
        # Linear planted beds at both ends of each skybridge.
        for x in (-4.7,-3.8,3.8,4.7):
            b.box((x,0,z+0.46),(1.25,3.8,0.42),"stone")
            b.box((x,0,z+0.71),(1.0,3.5,0.12),"green")
            b.sphere((x,0,z+1.15),0.68,"green_light",9,5)
        # Three open-air planted sky terraces on the front of each tower.
        for side in centers:
            b.box((side,-6.45,z),(9.0,4.3,0.38),"champagne")
            b.box((side,-6.45,z+0.22),(8.5,3.9,0.12),"paving")
            b.box((side,-8.35,z+0.88),(8.1,0.12,1.18),"glass_silver")
            for px in (-3.3,-1.8,1.8,3.3):
                b.box((side+px,-7.65,z+0.50),(1.15,0.82,0.50),"stone")
                b.box((side+px,-7.65,z+0.82),(0.98,0.65,0.12),"green")
                b.sphere((side+px,-7.65,z+1.42),0.62,"green_light",9,5)
    # The split crown: two parallel sculptural arches frame a high open portal.
    base_z=7.2+40*3.15+0.3
    for y in (-3.8,3.8):
        pts=[]
        for i in range(33):
            t=i/32
            x=-8.2+16.4*t
            z=base_z+21.0*math.sin(math.pi*t)
            pts.append((x,y,z))
        for a,c in zip(pts[:-1],pts[1:]):
            b.cylinder(a,c,0.42,"champagne",14)
    # Cross ties and a central beacon emphasize the crown.
    for x in [-7,-5,-3,-1,1,3,5,7]:
        t=(x+8.2)/16.4
        z=base_z+21.0*math.sin(math.pi*t)
        b.cylinder((x,-3.8,z),(x,3.8,z),0.16,"silver",10)
    b.cylinder((0,0,base_z+20.5),(0,0,base_z+27.5),0.15,"champagne",12,0.035)
    # Roof garden crowns and parapets.
    for side,floors in zip(centers,(40,38)):
        z=z0+floors*fh
        b.box((side,0,z+0.18),(6.8,6.3,0.3),"paving_alt")
        for y in (-2.8,2.8):
            b.box((side,y,z+0.55),(6.3,0.16,0.85),"glass_silver")
    b.flush()
    save_checkpoint("03_crown_and_gardens")

# ---- STAGE 04: public realm, trees, people, cars, water and signage -----------
def stage_04_public_realm():
    b = MeshBatch("04 PUBLIC REALM")
    # Reflecting pool and pale stone rim in the foreground.
    b.box((0,-20.2,0.79),(22.0,8.1,0.12),"champagne")
    b.box((0,-20.2,0.87),(21.3,7.5,0.08),"water")
    # Pool-end steps and paving grid.
    for x in range(-24,25,4):
        b.box((x,-14.8,0.78),(0.055,3.0,0.035),"paving_alt")
    for y in (-12,-8,-4):
        b.box((0,y,0.77),(45,0.045,0.03),"paving_alt")
    # Low landscape beds, shrubs, and planted edges.
    for x in (-26,-20,-14,14,20,26):
        for y in (-18,17):
            b.box((x,y,0.9),(4.2,3.0,0.55),"stone")
            b.box((x,y,1.22),(3.8,2.55,0.18),"green")
            for dx in (-0.9,0,0.9):
                b.sphere((x+dx,y,2.0),0.85,"green_light",10,6)
    # A double row of trees frames the arrival axis.
    for x in (-27,-21,-15,15,21,27):
        for y in (-8,12,21):
            h=4.2+(abs(x+y)%3)*0.35
            b.cylinder((x,y,0.9),(x,y,0.9+h*0.52),0.24,"trunk",10,0.12)
            b.sphere((x,y,0.9+h*0.67),1.55,"green",12,7)
            b.sphere((x+0.48,y+0.12,0.9+h*0.76),0.92,"green_light",10,6)
    # Two small urban context blocks keep the scale readable without crowding the hero.
    for x,y,w,d,h in [(-27,9,9,12,15),(27,10,9,12,18),(-28,-5,7,8,10),(28,-5,7,8,11)]:
        b.box((x,y,0.85+h/2),(w,d,h),"concrete")
        for floor in range(int(h/3)):
            zz=2.0+floor*3
            b.box((x,y-d/2-0.08,zz),(w*0.82,0.12,1.65),"glass_silver")
            for j in range(4):
                xx=x-w*0.38+j*w*0.25
                b.box((xx,y-d/2-0.16,zz),(0.07,0.12,1.8),"silver")
    # Vehicles along the arrival lane; simple but scaled silhouettes.
    for x,y in [(-8,-25),(0,-25),(8,-25)]:
        b.box((x,y,1.22),(3.65,1.75,0.85),"car")
        b.box((x,y+0.06,1.82),(2.05,1.38,0.62),"glass_silver")
        for wx in (-1.12,1.12):
            for wy in (-0.86,0.86):
                b.cylinder((x+wx,y+wy,0.95),(x+wx,y+wy+0.07,0.95),0.38,"rubber",12)
    # Human-scale silhouettes at the entrance and pool walk.
    for i,(x,y) in enumerate([(-9,-12),(-6,-10),(-2,-13),(3,-11),(7,-14),(10,-10),(-4,-18),(5,-18),(14,-6),(-14,-5)]):
        h=1.68+(i%3)*0.06
        b.cylinder((x,y,0.9),(x,y,0.9+h*0.62),0.18,"human",9,0.14)
        b.sphere((x,y,0.9+h*0.82),0.18,"human",10,6)
        # subtle arm gestures
        b.cylinder((x-0.22,y,1.55),(x-0.38,y-0.04,1.18),0.065,"human",7)
        b.cylinder((x+0.22,y,1.55),(x+0.38,y+0.04,1.25),0.065,"human",7)
    # Fine bollard lights.
    for x in (-20,-15,-10,10,15,20):
        b.cylinder((x,-16,0.9),(x,-16,1.8),0.08,"champagne",8)
        b.sphere((x,-16,1.85),0.12,"white",8,4)
    b.flush()

    # Architectural signage as editable font converted to mesh only for export.
    bpy.ops.object.text_add(location=(0,-12.62,4.55),rotation=(math.pi/2,0,0))
    sign=bpy.context.object
    sign.name="ZAEEM TOWER | podium signage"
    sign.data.body="ZAEEM TOWER"
    sign.data.align_x="CENTER"
    sign.data.size=0.95
    sign.data.extrude=0.018
    sign.data.bevel_depth=0.006
    sign.data.materials.append(M["white"])
    bpy.ops.object.convert(target="MESH")
    sign=bpy.context.object
    for c in list(sign.users_collection):
        c.objects.unlink(sign)
    EXPORT.objects.link(sign)
    bpy.context.view_layer.update()
    save_checkpoint("04_public_realm")

# ---- STAGE 05: lighting, cameras, final save, GLB export and review renders --
def aim(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def add_area(name, location, power, color, size, target):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=power
    data.color=color
    data.shape="DISK"
    data.size=size
    obj=bpy.data.objects.new(name,data)
    PRESENTATION.objects.link(obj)
    obj.location=location
    aim(obj,target)
    return obj

def make_camera(name, location, target, lens=42):
    data=bpy.data.cameras.new(name)
    data.lens=lens
    obj=bpy.data.objects.new(name,data)
    PRESENTATION.objects.link(obj)
    obj.location=location
    aim(obj,target)
    return obj

def stage_05_presentation_export():
    # Bright daylight world and a balanced multi-source studio/sun rig.
    world=bpy.data.worlds.new("ZAEEM | bright blue daylight")
    SCENE.world=world
    world.use_nodes=True
    sky=world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type="NISHITA"
    sky.sun_elevation=math.radians(38)
    sky.sun_rotation=math.radians(225)
    sky.air_density=1.15
    sky.ozone_density=1.0
    bg=world.node_tree.nodes["Background"]
    sky_mix=world.node_tree.nodes.new("ShaderNodeMixRGB")
    sky_mix.blend_type="MIX"
    sky_mix.inputs[0].default_value=0.38
    sky_mix.inputs[2].default_value=(0.18,0.39,0.58,1.0)
    world.node_tree.links.new(sky.outputs["Color"],sky_mix.inputs[1])
    world.node_tree.links.new(sky_mix.outputs["Color"],bg.inputs["Color"])
    bg.inputs["Strength"].default_value=0.72

    # A cyclorama backdrop: a continuous floor-to-wall curve, so the
    # hero render has no harsh flat-ground horizon. This is studio-only,
    # never included in the exported building GLB.
    studio_mat=make_mat("Studio | cool pearl cyclorama",(0.34,0.46,0.52),0.0,0.92)
    profile=[(-1200.0,-0.12),(150.0,-0.12)]
    radius=80.0
    for j in range(1,25):
        angle=-math.pi/2 + (math.pi/2)*j/24
        profile.append((150.0+radius*math.cos(angle),
                        radius-0.12+radius*math.sin(angle)))
    profile.append((230.0,1100.0))
    width=1400.0
    n=len(profile)
    verts=[(-width,y,z) for y,z in profile]+[(width,y,z) for y,z in profile]
    faces=[(i,i+1,n+i+1,n+i) for i in range(n-1)]
    backdrop_mesh=bpy.data.meshes.new("Studio | seamless curved cyclorama")
    backdrop_mesh.from_pydata(verts,[],faces)
    backdrop_mesh.materials.append(studio_mat)
    backdrop_mesh.update()
    backdrop=bpy.data.objects.new("STUDIO | seamless cyclorama",backdrop_mesh)
    PRESENTATION.objects.link(backdrop)
    for poly in backdrop_mesh.polygons:
        poly.use_smooth=True

    sun_data=bpy.data.lights.new("Clear daylight sun","SUN")
    sun_data.energy=3.0
    sun_data.angle=math.radians(18)
    sun=bpy.data.objects.new("Clear daylight sun",sun_data)
    PRESENTATION.objects.link(sun)
    sun.location=(-45,-55,85)
    aim(sun,(0,0,15))
    add_area("Warm key softbox",(75,-105,115),7200,(1.0,0.87,0.73),32,(0,0,62))
    add_area("Cool sky fill",(-82,30,105),6500,(0.58,0.78,1.0),36,(0,0,70))
    add_area("Podium fill",(0,-42,27),3800,(1.0,0.93,0.82),22,(0,-4,5))
    add_area("Crown rim",(25,55,175),5200,(0.75,0.87,1.0),26,(0,0,135))

    hero=make_camera("CAMERA | hero three-quarter",(150,-250,155),(0,-1,80),40)
    front=make_camera("CAMERA | front elevation",(0,-310,145),(0,0,80),38)
    aerial=make_camera("CAMERA | elevated overview",(190,-220,190),(0,0,78),45)
    SCENE.camera=hero

    SCENE["Project"]="ZAEEM TOWER"
    SCENE["Reference"]="See zaeem-tower/BUILD_PLAN.md for researched architectural precedents."
    SCENE["Authoring"]="Procedural Blender scene; original geometry built in staged material batches."
    SCENE["Limitations"]="Architectural visualisation, not a structural engineering model. GLB receives web PBR materials; Blender studio lights/cameras are not included in GLB."

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)

    # Export only asset geometry and materials; the web viewer owns its camera/light rig.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in EXPORT.objects:
        if obj.type=="MESH":
            obj.select_set(True)
    bpy.context.view_layer.objects.active=next(o for o in EXPORT.objects if o.type=="MESH")
    bpy.ops.export_scene.gltf(
        filepath=GLB,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_yup=True,
    )
    print("EXPORTED GLB:",GLB,os.path.getsize(GLB))

    # Three genuine review renders, not just a viewport screenshot.
    SCENE.render.resolution_x=1280
    SCENE.render.resolution_y=1100
    SCENE.render.resolution_percentage=70
    SCENE.eevee.taa_render_samples=32
    for name,cam in (("hero",hero),("front",front),("aerial",aerial)):
        SCENE.camera=cam
        SCENE.render.filepath=os.path.join(RENDERS,name+".png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED:",name,os.path.getsize(SCENE.render.filepath))
    SCENE.render.resolution_percentage=100
    SCENE.eevee.taa_render_samples=64
    SCENE.camera=hero
    SCENE.render.filepath=os.path.join(RENDERS,"hero-final.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    validation={
        "project":"ZAEEM TOWER",
        "source_blend":BLEND,
        "web_glb":GLB,
        "mesh_objects":sum(1 for o in EXPORT.objects if o.type=="MESH"),
        "triangles":sum(len(p.vertices)-2 for o in EXPORT.objects if o.type=="MESH" for p in o.data.polygons),
        "render_engine":SCENE.render.engine,
        "review_renders":["hero.png","front.png","aerial.png"],
        "final_render":"hero-final.png",
        "known_limits":["Architectural visualization, not engineering documentation.","Procedural authored materials, not scanned PBR materials.","Blender studio lighting is not embedded into the GLB; the browser viewer provides real-time lighting."]
    }
    with open(os.path.join(OUT,"validation.json"),"w") as report:
        json.dump(validation,report,indent=2)
    print("FINAL BLEND:",BLEND,os.path.getsize(BLEND))
    print("VALIDATION:",json.dumps(validation))

# Explicit ordered stages. Each stage saves its own recoverable .blend.
stage_01_foundation()
stage_02_tower_massing()
stage_03_crown_and_gardens()
stage_04_public_realm()
stage_05_presentation_export()
print(json.dumps({
    "blend":BLEND,
    "glb":GLB,
    "renders":RENDERS,
    "checkpoints":CHECKPOINTS,
    "mesh_objects":sum(1 for o in bpy.data.objects if o.type=="MESH"),
    "triangles":sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=="MESH" for p in o.data.polygons),
},indent=2))
