"""
Просмотр сетки в OpenGL (PyOpenGL + GLFW).

Управление:
    ЛКМ + движение — вращение
    колесо         — зум
    W              — каркасный режим
    ESC            — выход
"""
import numpy as np
import glfw
from OpenGL.GL import (
    glClear, glClearColor, glEnable, glViewport, glMatrixMode,
    glLoadIdentity, glBegin, glEnd, glVertex3f, glColor3f,
    glRotatef, glTranslatef, glPolygonMode,
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST,
    GL_PROJECTION, GL_MODELVIEW, GL_TRIANGLES,
    GL_FRONT_AND_BACK, GL_FILL, GL_LINE,
)
from OpenGL.GLU import gluPerspective


class Viewer:
    def __init__(self, vertices, triangles, title="Depth mesh"):
        self.vertices = vertices
        self.triangles = triangles
        self.title = title

        self.yaw = 30.0
        self.pitch = 20.0
        self.distance = self._auto_distance()
        self.last_mouse = (0.0, 0.0)
        self.lmb = False
        self.wireframe = False

    def _auto_distance(self):
        if len(self.vertices) == 0:
            return 5.0
        size = np.linalg.norm(self.vertices.max(0) - self.vertices.min(0))
        return max(size * 1.5, 1.0)

    def _center(self):
        if len(self.vertices) == 0:
            return np.zeros(3)
        return (self.vertices.max(0) + self.vertices.min(0)) * 0.5

    # --- колбэки GLFW ---
    def _on_mouse_button(self, window, button, action, mods):
        if button == glfw.MOUSE_BUTTON_LEFT:
            self.lmb = (action == glfw.PRESS)

    def _on_cursor(self, window, x, y):
        if self.lmb:
            self.yaw += (x - self.last_mouse[0]) * 0.3
            self.pitch += (y - self.last_mouse[1]) * 0.3
            self.pitch = max(-89.0, min(89.0, self.pitch))
        self.last_mouse = (x, y)

    def _on_scroll(self, window, xoff, yoff):
        self.distance = max(0.1, self.distance * (1.0 - yoff * 0.1))

    def _on_key(self, window, key, scancode, action, mods):
        if action == glfw.PRESS:
            if key == glfw.KEY_ESCAPE:
                glfw.set_window_should_close(window, True)
            elif key == glfw.KEY_W:
                self.wireframe = not self.wireframe

    def run(self):
        if not glfw.init():
            raise RuntimeError("GLFW init failed")

        window = glfw.create_window(1024, 768, self.title, None, None)
        glfw.make_context_current(window)

        glfw.set_mouse_button_callback(window, self._on_mouse_button)
        glfw.set_cursor_pos_callback(window, self._on_cursor)
        glfw.set_scroll_callback(window, self._on_scroll)
        glfw.set_key_callback(window, self._on_key)

        glEnable(GL_DEPTH_TEST)

        while not glfw.window_should_close(window):
            w, h = glfw.get_framebuffer_size(window)
            glViewport(0, 0, w, h)
            glClearColor(0.08, 0.08, 0.10, 1.0)
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

            glMatrixMode(GL_PROJECTION)
            glLoadIdentity()
            gluPerspective(45.0, w / max(h, 1),
                           0.01 * self.distance, 100.0 * self.distance)

            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            glTranslatef(0, 0, -self.distance)
            glRotatef(self.pitch, 1, 0, 0)
            glRotatef(self.yaw, 0, 1, 0)
            c = self._center()
            glTranslatef(-c[0], -c[1], -c[2])

            self._draw()

            glfw.swap_buffers(window)
            glfw.poll_events()

        glfw.terminate()

    def _draw(self):
        if len(self.vertices) == 0:
            return

        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE if self.wireframe else GL_FILL)
        glBegin(GL_TRIANGLES)
        for a, b, c in self.triangles:
            for i in (a, b, c):
                x, y, z = self.vertices[i]
                glColor3f(0.3, 0.6, 0.9)
                glVertex3f(float(x), float(y), float(z))
        glEnd()