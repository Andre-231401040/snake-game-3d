# Small math / vector helpers.

import math

def vec_add(a, b): 
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])

def vec_sub(a, b): 
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])

def dot(a, b): 
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

def cross(a,b): 
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])

def norm(a):
    l = math.sqrt(dot(a,a))
    return (a[0]/l, a[1]/l, a[2]/l) if l != 0 else (0, 0, 0)

def distance(a,b):
    return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2)

def mul(a, s): 
    return (a[0]*s, a[1]*s, a[2]*s)

def add(a,b): 
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])

def lerp3(a,b,t): 
    return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t)
