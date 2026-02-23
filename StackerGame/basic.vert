#version 330 core

layout(location = 0) in vec3 position;

uniform vec3 offset;
uniform mat4 projection;
uniform mat4 view;

void main()
{
    vec4 worldPosition = vec4(position + offset, 1.0);
    gl_Position = projection * view * worldPosition;
}