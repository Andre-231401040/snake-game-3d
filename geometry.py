# Mesh generators: box, head (morph), sphere.

import math
from utils import vec_add, norm, lerp3

def box_mesh(center,size,yaw=0.0):
    hx = hy = hz = size/2
    verts = [
                (-hx,-hy,-hz),
                (hx,-hy,-hz),
                (hx,hy,-hz),
                (-hx,hy,-hz),
                (-hx,-hy,hz),
                (hx,-hy,hz),
                (hx,hy,hz),
                (-hx,hy,hz)
    ]
    c, s = math.cos(yaw), math.sin(yaw)

    def rot(v): 
        x, z = v[0], v[2]
        return (x*c - z*s, v[1], x*s + z*c)
    
    verts = [vec_add(rot(v), center) for v in verts]
    idx = [
            (0,1,2),
            (0,2,3),
            (4,6,5),
            (4,7,6),
            (0,4,5),
            (0,5,1),
            (2,6,7),
            (2,7,3),
            (0,3,7),
            (0,7,4),
            (1,5,6),
            (1,6,2)
    ]
    
    return [(verts[a], verts[b], verts[c]) for (a, b, c) in idx]

def head_mesh(center,size,yaw=0.0, t=0.0):
    hx = hy = hz = size/2
    base = [
            (-hx,-hy,-hz),
            (hx,-hy,-hz),
            (hx,hy,-hz),
            (-hx,hy,-hz),
            (-hx,-hy,hz),
            (hx,-hy,hz),
            (hx,hy,hz),
            (-hx,hy,hz)
    ]

    pointy = []
    for v in base:
        x, y, z = v
        if z > 0:
            x_target = x * 0.4
            z_target = z * 1.5
            y_target = y * 1.2 if y>0 else y * 0.8
        else:
            x_target = x * 0.9
            z_target = z * 0.8
            y_target = y
        pointy.append((x_target, y_target, z_target))
    
    c, s = math.cos(yaw), math.sin(yaw)

    def rot(v): 
        x, z = v[0], v[2] 
        return (x*c - z*s, v[1], x*s + z*c)
    
    verts=[]
    for bv, pv in zip(base, pointy):
        ler = lerp3(bv, pv, t)
        verts.append(vec_add(rot(ler), center))
    
    idx = [
            (0,1,2),
            (0,2,3),
            (4,6,5),
            (4,7,6),
            (0,4,5),
            (0,5,1),
            (2,6,7),
            (2,7,3),
            (0,3,7),
            (0,7,4),
            (1,5,6),
            (1,6,2)
    ]
    
    return [(verts[a],verts[b],verts[c]) for (a,b,c) in idx]

def sphere_mesh(center, radius, lat_steps=8, lon_steps=12):
    verts = []
    for i in range(lat_steps+1):
        theta = math.pi * i / lat_steps
        sin_t = math.sin(theta); cos_t = math.cos(theta)
        for j in range(lon_steps):
            phi = 2*math.pi * j / lon_steps
            x = radius * sin_t * math.cos(phi)
            y = radius * cos_t
            z = radius * sin_t * math.sin(phi)
            verts.append( (center[0]+x, center[1]+y, center[2]+z) )
    
    def idx(i, j): 
        return i*lon_steps + (j % lon_steps)
    
    faces = []
    for i in range(lat_steps):
        for j in range(lon_steps):
            a = idx(i,j); b = idx(i+1,j); c = idx(i,j+1); d = idx(i+1,j+1)
            if i != 0:
                faces.append( (verts[a], verts[b], verts[c]) )
            if i != lat_steps-1:
                faces.append( (verts[c], verts[b], verts[d]) )
    return faces

def tri_normal(tri):
    a, b, c = tri
    return norm(((b[1]-a[1])*(c[2]-a[2]) - (b[2]-a[2])*(c[1]-a[1]),
                 (b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2]),
                 (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])))