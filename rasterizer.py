# Software rasterizer with z-buffer, triangle rasterization, DDA line,
# and simple lighting helpers for phong/gouraud.

from config import WIDTH, HEIGHT, BG_COLOR
from utils import dot, add, norm

class Rasterizer:
    def __init__(self):
        self.width, self.height = WIDTH, HEIGHT
        self.clear()
        # lighting params
        self.light_dir = norm((0.3, 0.8, 0.5))
        self.ambient = 0.12
        self.specular_power = 24
        self.specular_strength = 0.5

    def clear(self):
        self.color_buffer = [BG_COLOR[:] for _ in range(self.width * self.height)]
        self.z_buffer = [float('inf')] * (self.width * self.height)

    def set_pixel(self, x, y, z, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            idx = y * self.width + x
            if z < self.z_buffer[idx]:
                self.z_buffer[idx] = z
                self.color_buffer[idx] = color

    def _lighting_per_pixel(self, normal, base_color, view_dir):
        ndotl = max(dot(normal, self.light_dir), 0.0)
        half = norm(add(self.light_dir, view_dir))
        ndoth = max(dot(normal, half), 0.0)
        spec = (ndoth ** self.specular_power) * self.specular_strength
        intensity = self.ambient + ndotl + spec
        return (
            int(max(0, min(255, base_color[0] * intensity))),
            int(max(0, min(255, base_color[1] * intensity))),
            int(max(0, min(255, base_color[2] * intensity))),
        )

    def draw_line_dda(self, p0, p1, color):
        x0,y0,z0 = p0
        x1,y1,z1 = p1
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy)))
        if steps == 0:
            self.set_pixel(int(round(x0)), int(round(y0)), z0, color)
            return
        
        x_inc = dx / steps
        y_inc = dy / steps
        z_inc = (z1 - z0) / steps
        x = x0; y = y0; z = z0
        for _ in range(steps+1):
            xi = int(round(x)); yi = int(round(y))
            self.set_pixel(xi, yi, z, color)
            x += x_inc; y += y_inc; z += z_inc

    def draw_triangle(self, p0, p1, p2, attrs=None, shading='flat', camera_forward=(0,0,1)):
        xs = [p0[0], p1[0], p2[0]]
        ys = [p0[1], p1[1], p2[1]]
        minx, maxx = max(0,int(min(xs))), min(self.width-1,int(max(xs)))
        miny, maxy = max(0,int(min(ys))), min(self.height-1,int(max(ys)))

        def edge(a,b,c): 
            return (c[0]-a[0])*(b[1]-a[1]) - (c[1]-a[1])*(b[0]-a[0])
        
        area = edge(p0,p1,p2)
        if abs(area) < 1e-6: 
            return
        
        view_dir = norm(camera_forward)
        for y in range(miny, maxy+1):
            for x in range(minx, maxx+1):
                w0 = edge(p1,p2,(x+0.5,y+0.5))
                w1 = edge(p2,p0,(x+0.5,y+0.5))
                w2 = edge(p0,p1,(x+0.5,y+0.5))
                if (w0*area >= 0) and (w1*area >= 0) and (w2*area >= 0):
                    alpha = w0/area 
                    beta = w1/area 
                    gamma = w2/area
                    z = alpha*p0[2] + beta*p1[2] + gamma*p2[2]
                    if shading == 'flat':
                        col = attrs.get('flat_color', (255,255,255))
                        self.set_pixel(x,y,z,col)
                    elif shading == 'gouraud':
                        vc = attrs.get('vertex_colors')
                        if vc is None:
                            col = attrs.get('flat_color', (255,255,255))
                        else:
                            r = alpha*vc[0][0] + beta*vc[1][0] + gamma*vc[2][0]
                            g = alpha*vc[0][1] + beta*vc[1][1] + gamma*vc[2][1]
                            b = alpha*vc[0][2] + beta*vc[1][2] + gamma*vc[2][2]
                            self.set_pixel(x,y,z,(int(r),int(g),int(b)))
                    elif shading == 'phong':
                        vnorms = attrs.get('vertex_normals_world')
                        if vnorms is None:
                            col = attrs.get('flat_color', (255,255,255))
                            self.set_pixel(x,y,z,col)
                        else:
                            nx = alpha*vnorms[0][0] + beta*vnorms[1][0] + gamma*vnorms[2][0]
                            ny = alpha*vnorms[0][1] + beta*vnorms[1][1] + gamma*vnorms[2][1]
                            nz = alpha*vnorms[0][2] + beta*vnorms[1][2] + gamma*vnorms[2][2]
                            n = norm((nx,ny,nz))
                            base_color = attrs.get('base_color', (200,200,200))
                            lit = self._lighting_per_pixel(n, base_color, view_dir)
                            self.set_pixel(x,y,z, lit)