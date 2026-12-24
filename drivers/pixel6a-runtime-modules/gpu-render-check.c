// SPDX-License-Identifier: MIT
/* Check a GPU shader with an offscreen EGL device context. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void check(int value, const char *message)
{
    if (!value) {
        fprintf(stderr, "%s. EGL error: %#x. GL error: %#x.\n",
                message, eglGetError(), glGetError());
        exit(1);
    }
}

static GLuint shader(GLenum type, const char *text)
{
    GLint valid;
    GLuint result = glCreateShader(type);
    glShaderSource(result, 1, &text, NULL);
    glCompileShader(result);
    glGetShaderiv(result, GL_COMPILE_STATUS, &valid);
    if (!valid) {
        char log[2048];
        glGetShaderInfoLog(result, sizeof(log), NULL, log);
        fprintf(stderr, "%s\n", log);
    }
    check(valid, "Shader compilation failed");
    return result;
}

int main(void)
{
    PFNEGLQUERYDEVICESEXTPROC devices = (void *)eglGetProcAddress("eglQueryDevicesEXT");
    PFNEGLQUERYDEVICESTRINGEXTPROC query = (void *)eglGetProcAddress("eglQueryDeviceStringEXT");
    PFNEGLGETPLATFORMDISPLAYEXTPROC display = (void *)eglGetProcAddress("eglGetPlatformDisplayEXT");
    EGLDeviceEXT found[16];
    EGLint count, n;
    EGLDisplay d = EGL_NO_DISPLAY;
    EGLConfig config;
    const EGLint attributes[] = { EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_RED_SIZE, 8,
        EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_NONE };
    const EGLint surface_attributes[] = { EGL_WIDTH, 64, EGL_HEIGHT, 64, EGL_NONE };
    const EGLint context_attributes[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
    const GLfloat vertices[] = { -0.8f, -0.8f, 0.8f, -0.8f, 0.0f, 0.8f };
    unsigned char center[4], corner[4];
    GLuint program, vs, fs;
    GLint valid;
    check(devices && query && display, "EGL device functions are absent");
    check(devices(16, found, &count), "EGL device query failed");
    for (int i = 0; i < count; i++) {
        const char *node = query(found[i], EGL_DRM_RENDER_NODE_FILE_EXT);
        if (node && !strcmp(node, "/dev/dri/renderD128")) {
            d = display(EGL_PLATFORM_DEVICE_EXT, found[i], NULL);
            break;
        }
    }
    check(d != EGL_NO_DISPLAY, "The GPU EGL device is absent");
    check(eglInitialize(d, NULL, NULL), "EGL initialization failed");
    check(eglBindAPI(EGL_OPENGL_ES_API), "EGL API selection failed");
    check(eglChooseConfig(d, attributes, &config, 1, &n) && n == 1,
          "EGL configuration selection failed");
    EGLSurface s = eglCreatePbufferSurface(d, config, surface_attributes);
    EGLContext c = eglCreateContext(d, config, EGL_NO_CONTEXT, context_attributes);
    check(s != EGL_NO_SURFACE && c != EGL_NO_CONTEXT, "EGL objects failed");
    check(eglMakeCurrent(d, s, s, c), "EGL context activation failed");
    const char *renderer = (const char *)glGetString(GL_RENDERER);
    printf("Renderer: %s.\n", renderer ? renderer : "absent");
    check(renderer && strstr(renderer, "Mali-G78") &&
          !strstr(renderer, "llvmpipe"), "The renderer is not Mali-G78");
    vs = shader(GL_VERTEX_SHADER, "attribute vec2 position; void main() { gl_Position = vec4(position, 0.0, 1.0); }");
    fs = shader(GL_FRAGMENT_SHADER, "precision mediump float; void main() { gl_FragColor = vec4(0.0, 1.0, 0.0, 1.0); }");
    program = glCreateProgram();
    glAttachShader(program, vs);
    glAttachShader(program, fs);
    glBindAttribLocation(program, 0, "position");
    glLinkProgram(program);
    glGetProgramiv(program, GL_LINK_STATUS, &valid);
    check(valid, "Shader linking failed");
    glUseProgram(program);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, vertices);
    glEnableVertexAttribArray(0);
    glViewport(0, 0, 64, 64);
    for (int i = 0; i < 3; i++) {
        glClearColor(1.0f, 0.0f, 0.0f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT);
        glDrawArrays(GL_TRIANGLES, 0, 3);
        glFinish();
        glReadPixels(32, 32, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, center);
        glReadPixels(1, 63, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, corner);
        check(glGetError() == GL_NO_ERROR, "GPU drawing failed");
        check(center[0] == 0 && center[1] == 255 && center[2] == 0,
              "The shader center pixel is incorrect");
        check(corner[0] == 255 && corner[1] == 0 && corner[2] == 0,
              "The background pixel is incorrect");
    }
    glDeleteProgram(program);
    glDeleteShader(vs);
    glDeleteShader(fs);
    eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(d, c);
    eglDestroySurface(d, s);
    eglTerminate(d);
    puts("Three offscreen shader and pixel checks pass.");
    return 0;
}
