from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time
enemies=[]
enemy_count=5

# Tank state
tank_pos = [-400, -400, 0]  # Start in open area (bottom-left quadrant)
tank_angle = 0  # degrees, facing positive x initially
normal_speed = 5  # Normal speed
speed_boost = 0  # Flag for speed boost (0 = normal, 1 = 2x speed, -1 = boost expired)

# Grid/map constants
GRID_LENGTH = 600
GRID_STEP = 60
WALL_HEIGHT = 50
WALL_THICKNESS = 10
TANK_SIZE = 20  # Half-size for collision detection
board_color_mode=0
board_colors=[
    (0.8,0.8,0.80,.6,0.6,0.6),
    (0.2,0.4,0.10,.6,0.3,0.5),
    (0.4,0.6,0.40,.2,0.4,0.2),
    (0.6,0.3,0.50,.6,0.2,0.2)
              ]
# bullets
bullets=[]
bullet_speed=10
bullet_size=5
#enemy bullet
enemy_bullets=[]
enemy_bullet_speed=5
enemy_bullet_size=5

#camera state
camera_angle=0
camera_height=800
camera_radius=1000
#first-person camera mode
first_person=False
eye_height=51.0
forward_sight=5.0
look_ahead=150

button_area = {'x': 400, 'y': 370, 'w': 200, 'h': 40}
score = 0
game_over = False
# Power-up ball states
Life_ball = None
powerup_active = False
tank_health = 100
collisions_to_game_over = 1
Speed_ball = None
speedup_active = False
boost_duration = 10  # Speed boost lasts for 10 seconds
last_boost_time = 0

# Maze walls: (x1, y1, x2, y2) for horizontal/vertical walls
walls = [
    # Outer boundaries
    (-GRID_LENGTH, -GRID_LENGTH, GRID_LENGTH, -GRID_LENGTH),  
    (-GRID_LENGTH, GRID_LENGTH, GRID_LENGTH, GRID_LENGTH),     
    (-GRID_LENGTH, -GRID_LENGTH, -GRID_LENGTH, GRID_LENGTH),   
    (GRID_LENGTH, -GRID_LENGTH, GRID_LENGTH, GRID_LENGTH),     
    
    # Inner maze walls for a more complex, unique layout
    (-300, -300, 300, -300),  
    (300, -300, 300, 300),    
    (-500, -100, -200, -100), 
    (-500, 200, -200, 200),   
    (-200, -300, -200, 0),    
    (200, 0, 200, 300),       
    (-100, 100, 100, 100),    
    (400, -200, 400, 100),    
]

def draw_tank():
    glPushMatrix()
    glTranslatef(tank_pos[0], tank_pos[1], tank_pos[2])
    glRotatef(tank_angle, 0, 0, 1)
    
    # Body
    glColor3f(0.3, 0.5, 0.3)
    glPushMatrix()
    glScalef(2, 1, 1)
    glutSolidCube(20)
    glPopMatrix()
    
    # Turret
    glColor3f(0.2, 0.4, 0.2)
    glPushMatrix()
    glTranslatef(0, 0, 20)
    glutSolidCube(15)
    glPopMatrix()
    
    # Barrel
    glColor3f(0.1, 0.1, 0.1)
    glPushMatrix()
    glTranslatef(15, 0, 20)
    glRotatef(90, 0, 1, 0)
    gluCylinder(gluNewQuadric(), 3, 3, 20, 10, 10)
    glPopMatrix()
    
    # Wheels
    glColor3f(0.1, 0.1, 0.1)
    for side in [-10, 10]:
        glPushMatrix()
        glTranslatef(0, side, 0)
        glRotatef(90, 0, 0, 1)
        gluCylinder(gluNewQuadric(), 10, 10, 40, 10, 10)
        glPopMatrix()
    
    glPopMatrix()

def draw_bullets():
    glColor3f(1, 0, 0)
    for i in bullets:
        glPushMatrix()
        glTranslatef(i["x"],i["y"],10)
        glutSolidSphere(bullet_size,10,10)
        glPopMatrix()

def draw_Life_ball():
    if Life_ball:
        glColor3f(0, 1, 1)
        glPushMatrix()
        glTranslatef(Life_ball['x'], Life_ball['y'], 20)
        glutSolidSphere(18, 20, 20)
        glPopMatrix()

def draw_Speed_ball():
    if Speed_ball:
        glColor3f(0.5, 0, 0.5)  # Purple color for speed power-up
        glPushMatrix()
        glTranslatef(Speed_ball['x'], Speed_ball['y'], 20)
        glutSolidSphere(18, 20, 20)
        glPopMatrix()

def update_bullets():
    global bullets, score, Life_ball, powerup_active, tank_health, collisions_to_game_over, Speed_ball, speedup_active, speed_boost, last_boost_time
    new_bullets = []
    for i in bullets:
        rad = math.radians(i["angle"])
        i['x'] += bullet_speed*math.cos(rad)
        i['y'] += bullet_speed*math.sin(rad)
        hit = False
        # Life ball collision
        if Life_ball and abs(i['x']-Life_ball['x']) < 20 and abs(i['y']-Life_ball['y']) < 20:
            Life_ball['hits'] += 1
            hit = True
            if Life_ball['hits'] >= 3:
                tank_health += 100
                collisions_to_game_over += 1
                Life_ball = None
                powerup_active = False
        # Speed ball collision
        if Speed_ball and abs(i['x']-Speed_ball['x']) < 20 and abs(i['y']-Speed_ball['y']) < 20:
            Speed_ball['hits'] += 1
            hit = True
            if Speed_ball['hits'] >= 1:
                speed_boost = 1
                last_boost_time = time.time()
                Speed_ball = None
                speedup_active = False
        for e in enemies:
            if 'health' not in e:
                e['health'] = 100
            if abs(i['x']-e["x"]) < 20 and abs(i['y'] - e['y']) < 20:
                e["health"] -= 50
                score += 10  #add 10 point per hit
                hit = True
                if e["health"] <= 0:
                    enemies.remove(e)
                    # If score >= 100 and no big enemy exists, big enemy banabe
                    if score >= 100 and not any(en.get("big", False) for en in enemies):
                        enemies.append(spawn_big_enemy())
                    else:
                        enemies.append(spawn_enemy())
                break
        if not hit and not bullet_hits_wall(i['x'], i['y'], bullet_size) and abs(i['x']) <= GRID_LENGTH and abs(i['y']) <= GRID_LENGTH:
            new_bullets.append(i)
    bullets = new_bullets
    # Check if speed boost has expired
    if speed_boost == 1 and time.time() - last_boost_time > boost_duration:
        speed_boost = -1  # Indicate boost has expired
    # Spawn powerups if not present and not active
    if not Life_ball and not powerup_active:
        if random.random() < 0.01:  # 1% chance per update
            Life_ball = spawn_Life_ball()
            powerup_active = True
    if not Speed_ball and not speedup_active:
        if random.random() < 0.01:  # 1% chance per update
            Speed_ball = spawn_Speed_ball()
            speedup_active = True

def drawText(x, y, text, r=1, g=1, b=1):
    glColor3f(r, g, b)
    glWindowPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

def draw_scoreboard():
    drawText(800, 760, "Scoreboard", 1, 1, 0)
    drawText(800, 730, f"Score: {score}", 0.8, 1, 0.8)
    if speed_boost == 1:
        drawText(800, 700, "Speed Boost Active!", 1, 0, 1)

def draw_enemy_bullets():
    glColor3f(0, 0, 1)
    for i in enemy_bullets:
        glPushMatrix()
        glTranslatef(i["x"],i["y"],10)
        glutSolidSphere(enemy_bullet_size,10,10)
        glPopMatrix()

def update_enemy_bullets():
    global enemy_bullets,score
    new_list=[]
    for i in enemy_bullets:
        rad=math.radians(i["angle"])
        i['x']+=enemy_bullet_speed*math.cos(rad)
        i['y']+=enemy_bullet_speed*math.sin(rad)
        if bullet_hits_wall(i['x'],i['y'],enemy_bullet_size):
            continue
        if bullet_hits_tank(i['x'],i['y'],enemy_bullet_size):
            score-=5
            continue 
        if abs(i['x'])<=GRID_LENGTH and abs(i['y'])<=GRID_LENGTH:
            new_list.append(i)
    enemy_bullets=new_list

def update_enemies():
    global enemies, enemy_bullets, tank_pos, game_over
    for e in enemies:
        rad = math.radians(e["angle"])
        next_x=e["x"] + 1*math.cos(rad)
        next_y=e["y"] + 1*math.sin(rad)
    
        if check_collision(next_x,next_y):
            e["angle"] = (e["angle"]+random.choice([90, -90, 180])) % 360
        else:
            e["x"]=next_x
            e["y"]=next_y
                # Game over if enemy collides with tank
        if abs(e["x"] - tank_pos[0]) < 20 and abs(e["y"] - tank_pos[1]) < 20:
            game_over = True
        if time.time() - e['last_shot_time'] >= 3:
            enemy_bullets.append({"x": e["x"], "y": e["y"], "angle": e["angle"]})
            e['last_shot_time'] = time.time()

def draw_grid():
    global board_color_mode,board_colors
    l_r,l_g,l_b,d_r,d_g,d_b=board_colors[board_color_mode]
    glBegin(GL_QUADS)
    for i in range(-GRID_LENGTH, GRID_LENGTH, GRID_STEP):
        for j in range(-GRID_LENGTH, GRID_LENGTH, GRID_STEP):
            if (i // GRID_STEP + j // GRID_STEP) % 2 == 0:
                glColor3f(l_r,l_g,l_b)
            else:
                glColor3f(d_r,d_g,d_b)
            glVertex3f(i, j, 0)
            glVertex3f(i + GRID_STEP, j, 0)
            glVertex3f(i + GRID_STEP, j + GRID_STEP, 0)
            glVertex3f(i, j + GRID_STEP, 0)
    glEnd()

def draw_walls():
    glColor3f(0.4, 0.4, 0.4)
    for wall in walls:
        x1, y1, x2, y2 = wall
        if x1 == x2:  # vertical wall
            length = abs(y2 - y1)
            glPushMatrix()
            glTranslatef(x1, (y1 + y2)/2, WALL_HEIGHT/2)
            glScalef(WALL_THICKNESS, length, WALL_HEIGHT)
            glutSolidCube(1)
            glPopMatrix()
        else:
            length = abs(x2 - x1)
            glPushMatrix()
            glTranslatef((x1 + x2)/2, y1, WALL_HEIGHT/2)
            glScalef(length, WALL_THICKNESS, WALL_HEIGHT)
            glutSolidCube(1)
            glPopMatrix()

def check_collision(new_x, new_y):
    for wall in walls:
        x1, y1, x2, y2 = wall
        tank_min_x, tank_max_x = new_x - TANK_SIZE, new_x + TANK_SIZE
        tank_min_y, tank_max_y = new_y - TANK_SIZE, new_y + TANK_SIZE
        if x1 == x2:
            wall_min_y = min(y1, y2) - WALL_THICKNESS/2
            wall_max_y = max(y1, y2) + WALL_THICKNESS/2
            wall_min_x = x1 - WALL_THICKNESS/2
            wall_max_x = x1 + WALL_THICKNESS/2
            if (wall_min_x <= tank_max_x and tank_min_x <= wall_max_x and
                wall_min_y <= tank_max_y and tank_min_y <= wall_max_y):
                return True
        else:
            wall_min_x = min(x1, x2) - WALL_THICKNESS/2
            wall_max_x = max(x1, x2) + WALL_THICKNESS/2
            wall_min_y = y1 - WALL_THICKNESS/2
            wall_max_y = y1 + WALL_THICKNESS/2
            if (wall_min_x <= tank_max_x and tank_min_x <= wall_max_x and
                wall_min_y <= tank_max_y and tank_min_y <= wall_max_y):
                return True
    return False

def bullet_hits_wall(new_x, new_y,size=5):
    for wall in walls:
        x1, y1, x2, y2 = wall
        bullet_min_x, bullet_max_x = new_x-size, new_x + size
        bullet_min_y, bullet_max_y = new_y -size, new_y + size
        if x1 == x2:
            wall_min_y = min(y1, y2) - WALL_THICKNESS/2
            wall_max_y = max(y1, y2) + WALL_THICKNESS/2
            wall_min_x = x1 - WALL_THICKNESS/2
            wall_max_x = x1 + WALL_THICKNESS/2
        else:
            wall_min_x = min(x1, x2) - WALL_THICKNESS/2
            wall_max_x = max(x1, x2) + WALL_THICKNESS/2
            wall_min_y = y1 - WALL_THICKNESS/2
            wall_max_y = y1 + WALL_THICKNESS/2
        if (wall_min_x <= bullet_max_x and bullet_min_x <= wall_max_x and
                wall_min_y <= bullet_max_y and bullet_min_y <= wall_max_y):
                return True
    return False

def bullet_hits_tank(x,y,size=5):
    tank_min_x=tank_pos[0]-TANK_SIZE
    tank_max_x=tank_pos[0]+TANK_SIZE
    tank_min_y=tank_pos[1]-TANK_SIZE
    tank_max_y=tank_pos[1]+TANK_SIZE
    bullet_min_x, bullet_max_x = x-size, x + size
    bullet_min_y, bullet_max_y = y -size, y + size
    if (tank_min_x <= bullet_max_x and bullet_min_x <= tank_max_x and
            tank_min_y <= bullet_max_y and bullet_min_y <= tank_max_y):
        return True
    return False

def spawn_enemy():
    while True:
        x=random.randint(-GRID_LENGTH+100,GRID_LENGTH-100)
        y=random.randint(-GRID_LENGTH+100,GRID_LENGTH-100)
        if not check_collision(x,y):
            return {"x":x,"y":y,"angle":random.randint(0,360),"last_shot_time": time.time()}

def spawn_big_enemy():
    while True:
        x = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        y = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        if not check_collision(x, y):
            return {"x": x, "y": y, "angle": random.randint(0, 360), "health": 200, "big": True,"last_shot_time": time.time()}

def spawn_Life_ball():
    while True:
        x = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        y = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        if not check_collision(x, y):
            return {'x': x, 'y': y, 'hits': 0}

def spawn_Speed_ball():
    while True:
        x = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        y = random.randint(-GRID_LENGTH+100, GRID_LENGTH-100)
        if not check_collision(x, y):
            return {'x': x, 'y': y, 'hits': 0}

for i in range(enemy_count):
    enemies.append(spawn_enemy())

def draw_enemy(enemy):
    glPushMatrix()
    glTranslatef(enemy["x"],enemy["y"],0)
    glRotatef(enemy["angle"], 0, 0, 1)
    if enemy.get("big", False):
        #Big tank: yellow and green, larger
        glColor3f(1, 1, 0)  # Yellow body
        glPushMatrix()
        glScalef(3, 1.5, 1.5)
        glutSolidCube(30)
        glPopMatrix()
        glColor3f(0, 1, 0)  # Green turret
        glPushMatrix()
        glTranslatef(0, 0, 30)
        glutSolidCube(22)
        glPopMatrix()
        glColor3f(0.2, 0.2, 0)
        glPushMatrix()
        glTranslatef(22, 0, 30)
        glRotatef(90, 0, 1, 0)
        gluCylinder(gluNewQuadric(), 5, 5, 30, 10, 10)
        glPopMatrix()
        glColor3f(0.2, 0.2, 0)
        for side in [-15, 15]:
            glPushMatrix()
            glTranslatef(0, side, 0)
            glRotatef(90, 0, 0, 1)
            gluCylinder(gluNewQuadric(), 15, 15, 60, 10, 10)
            glPopMatrix()
    else:
        # Normal enemy: purple
        glColor3f(0.5, 0.2, 0.5)
        glPushMatrix()
        glScalef(2, 1, 1)
        glutSolidCube(20)
        glPopMatrix()
        
        # Turret
        glColor3f(0.4, 0.1, 0.4)
        glPushMatrix()
        glTranslatef(0, 0, 20)
        glutSolidCube(15)
        glPopMatrix()
        
        # Barrel
        glColor3f(0.2, 0.0, 0.2)
        glPushMatrix()
        glTranslatef(15, 0, 20)
        glRotatef(90, 0, 1, 0)
        gluCylinder(gluNewQuadric(), 3, 3, 20, 10, 10)
        glPopMatrix()
        
        # Wheels
        glColor3f(0.2, 0.0, 0.2)
        for side in [-10, 10]:
            glPushMatrix()
            glTranslatef(0, side, 0)
            glRotatef(90, 0, 0, 1)
            gluCylinder(gluNewQuadric(), 10, 10, 40, 10, 10)
            glPopMatrix()
    
    glPopMatrix()
    #Draw health bar above enemy
    draw_health_bar(enemy["x"], enemy["y"], enemy.get("health", 100), max_health=200 if enemy.get("big", False) else 100)

def draw_health_bar(x, y, health, max_health=100, width=60, height=10 ):
    glPushMatrix()
    glTranslatef(x, y, 60)
    # Background (red)
    glColor3f(1, 0, 0)
    glBegin(GL_QUADS)
    glVertex3f(-width/2, 0, 0)
    glVertex3f(width/2, 0, 0)
    glVertex3f(width/2, height, 0)
    glVertex3f(-width/2, height, 0)
    glEnd()
    # Foreground (green)
    glColor3f(0, 1, 0)
    health_width = (health/max_health) * width
    glBegin(GL_QUADS)
    glVertex3f(-width/2, 0, 0)
    glVertex3f(-width/2 + health_width, 0, 0)
    glVertex3f(-width/2 + health_width, height, 0)
    glVertex3f(-width/2, height, 0)
    glEnd()
    glPopMatrix()

def draw_restart_button():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glColor3f(0.0, 0.0, 0.0)
    x = button_area['x']
    y = button_area['y']
    w = button_area['w']
    h = button_area['h']
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()
    drawText(x + 70, y + 10, "RESTART")
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def keyboardListener(key, x, y):
    global tank_pos, tank_angle, board_color_mode, speed_boost
    current_speed = normal_speed * (2 if speed_boost == 1 else 1)
    if key == b'w':
        rad = math.radians(tank_angle)
        new_x = tank_pos[0] + current_speed * math.cos(rad)
        new_y = tank_pos[1] + current_speed * math.sin(rad)
        if (not check_collision(new_x, new_y) and
            abs(new_x) <= GRID_LENGTH - TANK_SIZE and
            abs(new_y) <= GRID_LENGTH - TANK_SIZE):
            tank_pos[0] = new_x
            tank_pos[1] = new_y
    if key == b's':
        rad = math.radians(tank_angle)
        new_x = tank_pos[0] - current_speed * math.cos(rad)
        new_y = tank_pos[1] - current_speed * math.sin(rad)
        if (not check_collision(new_x, new_y) and
            abs(new_x) <= GRID_LENGTH - TANK_SIZE and
            abs(new_y) <= GRID_LENGTH - TANK_SIZE):
            tank_pos[0] = new_x
            tank_pos[1] = new_y
    if key == b'a':
        tank_angle = (tank_angle + 5) % 360
    if key == b'd':
        tank_angle = (tank_angle - 5) % 360
    if key==b"u":
        rad=math.radians(tank_angle)
        #front bullet
        bullets.append({"x":tank_pos[0],"y":tank_pos[1],"angle":tank_angle})
        #back bullet
        bullets.append({"x":tank_pos[0],"y":tank_pos[1],"angle":(tank_angle+180)%360})
    if key==b'n':
        board_color_mode=(board_color_mode+1)%len(board_colors)

def specialKeyListener(key, x, y):
    global camera_angle,camera_height
    if key == GLUT_KEY_UP:
        camera_height+=10
    if key == GLUT_KEY_DOWN:
        camera_height-=10
    if key == GLUT_KEY_LEFT:
        camera_angle -= 5 
    if key == GLUT_KEY_RIGHT:
        camera_angle+= 5  

def mouseListener(button, state, x, y):
    global bullets, first_person, game_over
    if game_over:
        # Check if click is inside restart button
        bx, by, bw, bh = 450, 350, 100, 40
        if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
            if bx <= x <= bx + bw and (800 - by - bh) <= y <= (800 - by):
                reset_game()
        return
    if button==GLUT_LEFT_BUTTON and state==GLUT_DOWN:
        rad=math.radians(tank_angle)
        bullet_x=tank_pos[0]+30*math.cos(rad)
        bullet_y=tank_pos[1]+30*math.sin(rad)
        bullets.append({"x":bullet_x,"y":bullet_y,"angle":tank_angle})
    elif button==GLUT_RIGHT_BUTTON and state==GLUT_DOWN:
        first_person=not first_person

def setupCamera():
    glMatrixMode(GL_PROJECTION)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(90, 1.25, 0.1, 2000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    if first_person:
        rad=math.radians(tank_angle)
        eye_x=tank_pos[0]+forward_sight*math.cos(rad)
        eye_y=tank_pos[1]+forward_sight*math.sin(rad)
        eye_z=eye_height
        look_x=eye_x+look_ahead*math.cos(rad)
        look_y=eye_y+look_ahead*math.sin(rad)
        look_z=eye_height
        gluLookAt(eye_x,eye_y,eye_z,look_x,look_y,look_z, 0, 0, 1)
    else:       
        rad=math.radians(camera_angle)
        camX=camera_radius*math.cos(rad)
        camY=camera_radius*math.sin(rad)
        camZ=camera_height
        gluLookAt(camX,camY,camZ, 0, 0, 0, 0, 0, 1)

def idle():
    if not game_over:
        update_bullets()
        update_enemy_bullets()
        update_enemies()
    glutPostRedisplay()

def show_game_over():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    drawText(450, 400, "GAME OVER", 1, 0, 0)
    #Draw restart button and er position
    x, y, w, h = 450, 350, 100, 40
    glColor3f(0.2, 0.2, 0.2)
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()
    drawText(x + 10, y + 13, "RESTART", 1, 1, 1)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def reset_game():
    global enemies, bullets, enemy_bullets, tank_pos, tank_angle, score, game_over, tank_health, collisions_to_game_over, Life_ball, powerup_active, Speed_ball, speedup_active, speed_boost, last_boost_time
    enemies = []
    for i in range(enemy_count):
        enemies.append(spawn_enemy())
    bullets = []
    enemy_bullets = []
    tank_pos = [-400, -400, 0]
    tank_angle = 0
    score = 0
    game_over = False
    tank_health = 100
    collisions_to_game_over = 1
    Life_ball = None
    powerup_active = False
    Speed_ball = None
    speedup_active = False
    speed_boost = 0
    last_boost_time = 0

def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, 1000, 800)
    setupCamera()
    draw_grid()
    draw_walls()
    draw_tank()
    draw_bullets()
    draw_enemy_bullets()
    for e in enemies:
        draw_enemy(e)
    draw_Life_ball()
    draw_Speed_ball()
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    draw_scoreboard()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    if game_over:
        show_game_over()
        glutSwapBuffers()
        return
    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"Tank Maze Game")
    glEnable(GL_DEPTH_TEST)
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__ == "__main__":
    main()