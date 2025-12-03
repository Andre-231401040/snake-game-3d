# Main application: GUI loop, rendering orchestration, minimap + effects.

import tkinter as tk
import time, random, math
from config import MAX_SPEED, MOVE_SPEED, SEGMENT_SIZE, WIDTH, HEIGHT, SCALE, FPS, BG_COLOR, COLOR_GRASS, COLOR_SEGMENT, COLOR_HEAD, COLOR_WALL
from utils import dot, vec_sub, cross, norm, add
from rasterizer import Rasterizer
from camera import Camera
from geometry import box_mesh, sphere_mesh, head_mesh
from snake import Snake3D

class App:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=WIDTH*SCALE, height=HEIGHT*SCALE, bg='black')
        self.canvas.pack()
        self.img = tk.PhotoImage(width=WIDTH, height=HEIGHT)
        self.img_zoom = self.img.zoom(SCALE, SCALE)
        self.canvas_img = self.canvas.create_image(0,0,anchor='nw',image=self.img_zoom)
        self.score_text = self.canvas.create_text(10,10,anchor='nw',fill='white',font=('Consolas',14),text='Score: 0')
        self.rast = Rasterizer()
        self.camera = Camera()
        self.snake = Snake3D()

        # walls
        self.map_walls = []
        for x in range(-10,11):
            self.map_walls.append((x,0,0)); self.map_walls.append((x,0,20))
        for z in range(0,21):
            self.map_walls.append((-10,0,z)); self.map_walls.append((10,0,z))

        # grass
        self.grass_blades = []
        for _ in range(120):
            gx = random.uniform(-9.5, 9.5); gz = random.uniform(0.5, 19.5)
            tilt = random.uniform(-0.15, 0.15); h = random.uniform(0.12, 0.28)
            bottom = (gx, 0.0, gz); top = (gx + tilt, h, gz)
            self.grass_blades.append((bottom, top))

        # flags / state
        self.mini_reflect_vert = False
        self.prev_alive = True
        self.shake_timer = 0.0
        self.shake_duration = 0.6
        self.max_shear = 0.14

        self.turn_dir = 0 
        self.speed_mod = 0
        self.last_time = time.time()
        self.frame_delay = int(1000/FPS)
        self.mini_tag = "mini"
        self.debug_primitives = False

        root.bind("<KeyPress>", self.on_key); root.bind("<KeyRelease>", self.on_key_release)
        self.update_loop()

    def on_key(self, e):
        k = e.keysym.lower()
        if k in('a','left'): self.turn_dir = 1
        elif k in('d','right'): self.turn_dir = -1
        elif k in('w','up'): self.speed_mod = 1
        elif k in('s','down'): self.speed_mod = -1
        elif k == 'r' and not self.snake.alive: self.snake.reset()
        elif k == 'v': self.mini_reflect_vert = not self.mini_reflect_vert

    def on_key_release(self, e):
        k = e.keysym.lower()
        if k in('a','left','d','right'): self.turn_dir = 0
        elif k in('w','up','s','down'): self.speed_mod = 0

    # Bresenham line for minimap
    def bresenham(self, x0, y0, x1, y1):
        points = []
        dx = abs(x1-x0); dy = -abs(y1-y0)
        sx = 1 if x0 < x1 else -1 
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            points.append((x0,y0))
            if x0 == x1 and y0 == y1: break
            e2 = 2*err
            if e2 >= dy: err += dy; x0 += sx
            if e2 <= dx: err += dx; y0 += sy
        return points

    def midpoint_circle(self, cx, cy, r):
        points = set()
        x = 0; y = r; d = 1 - r
        while x <= y:
            pts = [
                (cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y), (cx - x, cy - y),
                (cx + y, cy + x), (cx - y, cy + x), (cx + y, cy - x), (cx - y, cy - x),
            ]
            for p in pts: points.add((int(p[0]), int(p[1])))
            if d < 0: d += 2*x + 3
            else:
                d += 2*(x-y) + 5
                y -= 1
            x += 1
        return list(points)

    def draw_minimap_at(self, ox, oy, map_px, reflect_x=False, reflect_y=False, tag="mini"):
        px_per_unit = map_px / 20
        self.canvas.create_rectangle(ox, oy, ox+map_px, oy+map_px, fill='#063', outline='#0A0', width=3, tags=tag)
        for w in self.map_walls:
            wx, wy, wz = w
            sx = int(ox+map_px/2+wx*px_per_unit)
            sy = int(oy+map_px-wz*px_per_unit)
            if reflect_x: sx = ox + map_px - (sx - ox)
            if reflect_y: sy = oy + map_px - (sy - oy)
            self.canvas.create_rectangle(sx-1,sy-1,sx+1,sy+1, fill='#333', outline='', tags=tag)
        
        segs = list(self.snake.segments)
        for i in range(len(segs)-1):
            x1, z1 = segs[i][0], segs[i][2]
            x2, z2 = segs[i+1][0], segs[i+1][2]
            sx1 = int(ox+map_px/2 + x1*px_per_unit)
            sy1 = int(oy+map_px - z1*px_per_unit)
            sx2 = int(ox+map_px/2 + x2*px_per_unit)
            sy2 = int(oy+map_px - z2*px_per_unit)
            if reflect_x:
                sx1 = ox + map_px - (sx1 - ox); sx2 = ox + map_px - (sx2 - ox)
            if reflect_y:
                sy1 = oy + map_px - (sy1 - oy); sy2 = oy + map_px - (sy2 - oy)
            for px,py in self.bresenham(sx1,sy1,sx2,sy2):
                self.canvas.create_rectangle(px,py,px+1,py+1, fill='#0F0' if i>0 else '#F33', outline='', tags=tag)
        
        fx,fz = self.snake.food['pos'][0], self.snake.food['pos'][2]
        sx = int(ox+map_px/2 + fx*px_per_unit); sy = int(oy+map_px - fz*px_per_unit)
        r_px = max(1, int(0.6 * px_per_unit * 0.5))  # FOOD_SIZE ~ 0.6
        circle_points = self.midpoint_circle(sx, sy, r_px)
        fill_color = '#F90' if self.snake.food['type']=='gouraud' else '#0CF'
        for px, py in circle_points:
            if reflect_x: px = ox + map_px - (px - ox)
            if reflect_y: py = oy + map_px - (py - oy)
            self.canvas.create_rectangle(px,py,px+1,py+1, fill=fill_color, outline='', tags=tag)

    def render_minimap(self):
        tag = self.mini_tag; self.canvas.delete(tag)
        map_px = 120; ox = WIDTH*SCALE - map_px - 20; oy = 20
        self.draw_minimap_at(ox, oy, map_px, reflect_x=False, reflect_y=False, tag=tag)
        ox2 = ox - map_px - 10
        self.draw_minimap_at(ox2, oy, map_px, reflect_x=True, reflect_y=self.mini_reflect_vert, tag=tag)

    def render_scene(self):
        self.rast.clear()
        # grass
        for bottom, top in self.grass_blades:
            pb = self.camera.project_point(bottom); pt = self.camera.project_point(top)
            if (pb is None) or (pt is None): continue
            shade = int(max(0, min(40, random.randint(-6,6))))
            gcol = (max(0, COLOR_GRASS[0]+shade), max(0, COLOR_GRASS[1]+shade), max(0, COLOR_GRASS[2]+shade))
            self.rast.draw_line_dda(pb, pt, gcol)
        # walls
        for w in self.map_walls:
            for tri in box_mesh(w, 0.9):
                sp = []
                for v in tri:
                    p = self.camera.project_point(v)
                    if p is None: break
                    sp.append(p)
                else:
                    n = cross(vec_sub(tri[1],tri[0]), vec_sub(tri[2],tri[0]))
                    bright = max(0.25, min(1, 0.5 + dot(norm(n),(0,1,0)) * 0.5))
                    col = tuple(int(cc*bright) for cc in COLOR_WALL)
                    self.rast.draw_triangle(sp[0],sp[1],sp[2], attrs={'flat_color':col}, shading='flat', camera_forward=self.camera.forward)
        # snake
        for i,seg in enumerate(self.snake.segments):
            if i == 0:
                t = 0.0
                if self.snake.speed > MOVE_SPEED:
                    t = min(1.0, (self.snake.speed - MOVE_SPEED) / (MAX_SPEED - MOVE_SPEED))
                for tri in head_mesh(seg, SEGMENT_SIZE, self.snake.heading, t):
                    sp = []
                    for v in tri:
                        p = self.camera.project_point(v)
                        if p is None: break
                        sp.append(p)
                    else:
                        n = cross(vec_sub(tri[1],tri[0]), vec_sub(tri[2],tri[0]))
                        bright = max(0.25, min(1, 0.5 + dot(norm(n),(0,1,0)) * 0.5))
                        col = tuple(int(cc*bright) for cc in COLOR_HEAD)
                        self.rast.draw_triangle(sp[0],sp[1],sp[2], attrs={'flat_color':col}, shading='flat', camera_forward=self.camera.forward)
            else:
                for tri in box_mesh(seg, SEGMENT_SIZE, self.snake.heading):
                    sp=[]
                    for v in tri:
                        p = self.camera.project_point(v)
                        if p is None: break
                        sp.append(p)
                    else:
                        n = cross(vec_sub(tri[1],tri[0]), vec_sub(tri[2],tri[0]))
                        bright = max(0.25, min(1, 0.5 + dot(norm(n),(0,1,0)) * 0.5))
                        col = tuple(int(cc*bright) for cc in COLOR_SEGMENT)
                        self.rast.draw_triangle(sp[0],sp[1],sp[2], attrs={'flat_color':col}, shading='flat', camera_forward=self.camera.forward)
        # food (gouraud/phong)
        food = self.snake.food; fpos = food['pos']
        faces = sphere_mesh(fpos, 0.6, lat_steps=6, lon_steps=10)
        if food['type'] == 'gouraud':
            vert_map = {}; verts = []
            for tri in faces:
                for v in tri:
                    if v not in vert_map:
                        vert_map[v] = len(verts); verts.append(v)
            vertex_colors = [ (0,0,0) ] * len(verts)
            for i,v in enumerate(verts):
                n = norm((v[0]-fpos[0], v[1]-fpos[1], v[2]-fpos[2])); base = food['base_color']
                ndotl = max(dot(n, self.rast.light_dir), 0.0)
                half = norm(add(self.rast.light_dir, self.camera.forward)); ndoth = max(dot(n, half), 0.0)
                spec = (ndoth ** self.rast.specular_power) * self.rast.specular_strength
                intensity = self.rast.ambient + ndotl + spec
                vertex_colors[i] = (int(max(0,min(255,base[0]*intensity))),
                                    int(max(0,min(255,base[1]*intensity))),
                                    int(max(0,min(255,base[2]*intensity))))
            for tri in faces:
                sp=[]; cols=[]
                for v in tri:
                    p = self.camera.project_point(v)
                    if p is None: break
                    sp.append(p); cols.append(vertex_colors[vert_map[v]])
                else:
                    self.rast.draw_triangle(sp[0],sp[1],sp[2], attrs={'vertex_colors':cols}, shading='gouraud', camera_forward=self.camera.forward)
        else:
            for tri in faces:
                sp=[]
                world_normals=[]
                for v in tri:
                    p = self.camera.project_point(v)
                    if p is None: break
                    sp.append(p); world_normals.append(norm((v[0]-fpos[0], v[1]-fpos[1], v[2]-fpos[2])))
                else:
                    self.rast.draw_triangle(sp[0],sp[1],sp[2], attrs={'vertex_normals_world':world_normals,'base_color':food['base_color']}, shading='phong', camera_forward=self.camera.forward)
        self.blit_to_photoimage()

    def blit_to_photoimage(self):
        rows=[]; w,h = self.rast.width, self.rast.height
        # update shake
        shear = 0.0
        if self.shake_timer > 0:
            factor = self.shake_timer / self.shake_duration
            osc = math.sin(self.shake_timer * 50.0)
            shear = self.max_shear * factor * osc
        for y in range(h):
            row_colors = [self.rast.color_buffer[y*w+x] for x in range(w)]
            if shear != 0.0:
                offset = int((y - h/2) * shear)
                if offset > 0:
                    shifted = [BG_COLOR] * offset + row_colors
                    shifted = shifted[:w]
                elif offset < 0:
                    shifted = row_colors[-offset:] + [BG_COLOR] * (-offset)
                    shifted = shifted[:w]
                else:
                    shifted = row_colors
            else:
                shifted = row_colors
            row = ['#%02x%02x%02x'%tuple(col) for col in shifted]
            rows.append('{'+' '.join(row)+'}')
        
        self.img.put(' '.join(rows))
        self.img_zoom = self.img.zoom(SCALE,SCALE)
        if self.shake_timer > 0:
            dx = int((self.shake_timer / self.shake_duration) * 4 * math.cos(time.time()*60))
            dy = int((self.shake_timer / self.shake_duration) * 4 * math.sin(time.time()*80))
            self.canvas.coords(self.canvas_img, dx, dy)
        else:
            self.canvas.coords(self.canvas_img, 0, 0)
        self.canvas.itemconfigure(self.canvas_img, image=self.img_zoom)
        self.canvas.image = self.img_zoom

    def update_loop(self):
        now = time.time()
        dt = now - self.last_time
        if dt > 0.1: dt = 0.1
        self.last_time = now
        # speed smoothing
        if self.speed_mod == 1:
            self.snake.speed = min(MAX_SPEED, self.snake.speed + dt*5)
        elif self.speed_mod == -1:
            self.snake.speed = max(1.0, self.snake.speed - dt*5)
        else:
            if self.snake.speed < MOVE_SPEED:
                self.snake.speed = min(MOVE_SPEED, self.snake.speed + dt*3)
            elif self.snake.speed > MOVE_SPEED:
                self.snake.speed = max(MOVE_SPEED, self.snake.speed - dt*3)
        self.snake.update(dt, self.turn_dir, self.map_walls)
        # trigger shake when collision just happened
        if self.prev_alive and not self.snake.alive:
            self.shake_timer = self.shake_duration
        self.prev_alive = self.snake.alive
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        head = self.snake.segments[0]
        cam_pos = (head[0]-math.sin(self.snake.heading)*3.2, 2.2, head[2]-math.cos(self.snake.heading)*3.2)
        cam_target = (head[0]+math.sin(self.snake.heading)*0.9, head[1]+0.4, head[2]+math.cos(self.snake.heading)*0.9)
        self.camera.look_at(cam_pos, cam_target)
        self.render_scene(); self.render_minimap()
        self.canvas.itemconfigure(self.score_text, text=f"Score: {self.snake.score} {'(DEAD) Press R' if not self.snake.alive else ''}")
        self.root.after(self.frame_delay, self.update_loop)