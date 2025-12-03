# Snake state, spawning food, movement & collision.

import math
import random
from collections import deque
from config import SEGMENT_LENGTH, SNAKE_INIT_LEN, SEGMENT_SIZE, MOVE_SPEED, FOOD_SIZE, TURN_SPEED
from utils import distance

class Snake3D:
    def __init__(self):
        self.reset()

    def reset(self):
        self.segments = deque([(0.0, 0.0, 10 - i * SEGMENT_LENGTH) for i in range(SNAKE_INIT_LEN)])
        self.heading = 0.0
        self.speed = MOVE_SPEED
        self.score = 0
        self.alive = True
        self.grow_pending = 0
        self.spawn_food()

    def spawn_food(self):
        while True:
            fx = random.uniform(-7.5, 7.5)
            fz = random.uniform(0.5, 18.5)
            if all(distance((fx,0,fz), s) > SEGMENT_SIZE for s in self.segments):
                gouraud_colors = [ (240,120,60), (255,200,60) ]
                phong_colors   = [ (100,200,255), (120,255,180) ]
                t = random.choice(['gouraud','phong'])
                if t == 'gouraud':
                    color_choice = random.choice(gouraud_colors)
                    self.food = { 'pos': (fx,0.0,fz), 'type':'gouraud', 'base_color': color_choice }
                else:
                    color_choice = random.choice(phong_colors)
                    self.food = { 'pos': (fx,0.0,fz), 'type':'phong', 'base_color': color_choice }
                return

    def update(self, dt, turn_dir, walls):
        if not self.alive: 
            return

        self.heading -= turn_dir * TURN_SPEED * dt
        head = self.segments[0]
        dx = math.sin(self.heading) * self.speed * dt
        dz = math.cos(self.heading) * self.speed * dt
        new_head = (head[0] + dx, head[1], head[2] + dz)
        self.segments.appendleft(new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.segments.pop()
        # eating
        if distance(new_head, self.food['pos']) < (FOOD_SIZE + SEGMENT_SIZE) * 0.6:
            self.score += 1
            self.grow_pending += 3
            self.spawn_food()
        # collisions
        for w in walls:
            if distance(new_head, w) < 0.45 + SEGMENT_SIZE/2:
                self.alive = False
                return
        for s in list(self.segments)[3:]:
            if distance(new_head, s) < SEGMENT_SIZE*0.5:
                self.alive = False
                return