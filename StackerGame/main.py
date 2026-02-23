import glfw
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
import numpy as np
import pyrr
import math
from OpenGL.GLUT import *

def draw_text(x, y, text):

    # Disable shader
    glUseProgram(0)

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, 1000, 0, 800, -1, 1)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glDisable(GL_DEPTH_TEST)

    glColor3f(1.0, 1.0, 1.0)  # WHITE TEXT
    glRasterPos2f(x, y)

    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

    glEnable(GL_DEPTH_TEST)

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

    # Re-enable shader
    glUseProgram(shader)
# -----------------------------
# WINDOW SETUP
# -----------------------------
glfw.init()
window = glfw.create_window(1000, 800, "3D Stacker Game", None, None)
glfw.make_context_current(window)
glutInit()
glEnable(GL_DEPTH_TEST)

# -----------------------------
# SHADERS
# -----------------------------
vertex_shader = open("basic.vert").read()
fragment_shader = open("basic.frag").read()

shader = compileProgram(
    compileShader(vertex_shader, GL_VERTEX_SHADER),
    compileShader(fragment_shader, GL_FRAGMENT_SHADER)
)

glUseProgram(shader)

# -----------------------------
# CUBE GEOMETRY
# -----------------------------
cube_vertices = [
    -0.5,-0.5,-0.5,  0.5,-0.5,-0.5,  0.5,0.5,-0.5,
    0.5,0.5,-0.5,  -0.5,0.5,-0.5,  -0.5,-0.5,-0.5,

    -0.5,-0.5,0.5,  0.5,-0.5,0.5,  0.5,0.5,0.5,
    0.5,0.5,0.5,  -0.5,0.5,0.5,  -0.5,-0.5,0.5,

    -0.5,0.5,0.5,  -0.5,0.5,-0.5,  -0.5,-0.5,-0.5,
    -0.5,-0.5,-0.5,  -0.5,-0.5,0.5,  -0.5,0.5,0.5,

    0.5,0.5,0.5,  0.5,0.5,-0.5,  0.5,-0.5,-0.5,
    0.5,-0.5,-0.5,  0.5,-0.5,0.5,  0.5,0.5,0.5,

    -0.5,-0.5,-0.5,  0.5,-0.5,-0.5,  0.5,-0.5,0.5,
    0.5,-0.5,0.5,  -0.5,-0.5,0.5,  -0.5,-0.5,-0.5,

    -0.5,0.5,-0.5,  0.5,0.5,-0.5,  0.5,0.5,0.5,
    0.5,0.5,0.5,  -0.5,0.5,0.5,  -0.5,0.5,-0.5,
]

cube_vertices = np.array(cube_vertices, dtype=np.float32)

VAO = glGenVertexArrays(1)
VBO = glGenBuffers(1)

glBindVertexArray(VAO)
glBindBuffer(GL_ARRAY_BUFFER, VBO)
glBufferData(GL_ARRAY_BUFFER, cube_vertices.nbytes, cube_vertices, GL_STATIC_DRAW)

glEnableVertexAttribArray(0)
glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)

# -----------------------------
# GAME VARIABLES
# -----------------------------
cube_positions = []
active_cube_pos = [0.0, 0.5, 0.0]

current_layer = 0
is_sliding = True
falling = False

speed = 2
move_range = 4
fall_speed = 0.08
align_threshold = 0.6

score = 0

# SPACE press detection
space_pressed_last_frame = False

# -----------------------------
# UNIFORMS
# -----------------------------
offset_loc = glGetUniformLocation(shader, "offset")
color_loc = glGetUniformLocation(shader, "cubeColor")
proj_loc = glGetUniformLocation(shader, "projection")
view_loc = glGetUniformLocation(shader, "view")

projection = pyrr.matrix44.create_perspective_projection_matrix(
    60, 1000/800, 0.1, 100
)
glUniformMatrix4fv(proj_loc, 1, GL_FALSE, projection)

# -----------------------------
# MAIN LOOP
# -----------------------------
while not glfw.window_should_close(window):

    glfw.poll_events()
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    time = glfw.get_time()

    # Camera
    view = pyrr.matrix44.create_look_at(
        eye=[8, 6 + current_layer * 0.5, 18],
        target=[0, current_layer * 0.5, 0],
        up=[0, 1, 0]
    )
    glUniformMatrix4fv(view_loc, 1, GL_FALSE, view)

    # -----------------------------
    # Sliding Logic
    # -----------------------------
    if is_sliding and not falling:
        active_cube_pos[0] = math.sin(time * speed) * move_range

    # -----------------------------
    # SPACE (Single Press Detection)
    # -----------------------------
    space_current = glfw.get_key(window, glfw.KEY_SPACE) == glfw.PRESS

    if space_current and not space_pressed_last_frame:
        if is_sliding and not falling:
            is_sliding = False
            falling = True

    space_pressed_last_frame = space_current

    # -----------------------------
    # Falling Logic
    # -----------------------------
    if falling:
        active_cube_pos[1] -= fall_speed
        target_y = current_layer + 0.5

        if active_cube_pos[1] <= target_y:

            if current_layer == 0:
                cube_positions.append(active_cube_pos.copy())
                current_layer += 1
                score += 1
            else:
                prev_x = cube_positions[-1][0]

                if abs(active_cube_pos[0] - prev_x) <= align_threshold:
                    cube_positions.append(active_cube_pos.copy())
                    current_layer += 1
                    score += 1
                else:
                    # Game Over Reset
                    cube_positions = []
                    current_layer = 0
                    score = 0

            active_cube_pos = [0.0, current_layer + 0.5, 0.0]
            is_sliding = True
            falling = False

    # -----------------------------
    # Draw Stacked Cubes
    # -----------------------------
    for i, pos in enumerate(cube_positions):
        glUniform3f(offset_loc, pos[0], pos[1], pos[2])

        if i % 2 == 0:
            glUniform3f(color_loc, 0.2, 0.6, 1.0)
        else:
            glUniform3f(color_loc, 1.0, 0.4, 0.4)

        glDrawArrays(GL_TRIANGLES, 0, 36)

    # -----------------------------
    # Draw Active Cube
    # -----------------------------
    glUniform3f(offset_loc, active_cube_pos[0], active_cube_pos[1], active_cube_pos[2])
    glUniform3f(color_loc, 1.0, 0.5, 0.0)
    glDrawArrays(GL_TRIANGLES, 0, 36)

    glfw.set_window_title(window, f"3D Stacker Game | Score: {score}")
    draw_text(20, 760, f"Score: {score}")
    draw_text(20, 730, "Press SPACE to release the cube")
    draw_text(20, 20, "Designed by Kushal Sharma M25CSA016")
    glfw.swap_buffers(window)

glfw.terminate()