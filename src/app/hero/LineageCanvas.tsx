import { useEffect, useRef } from 'react'

import { Mesh, Program, Renderer, Triangle } from 'ogl'

/*
  "Every decision has a trail."

  Thin meridians drift, pulses travel along a path into nodes, and the pointer
  becomes an inspection lens that sharpens the lines and shows the full path.
  Colours are read from the CSS tokens on mount and on theme change.
*/

const vertex = /* glsl */ `
attribute vec2 uv;
attribute vec2 position;
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position, 0.0, 1.0);
}
`

const fragment = /* glsl */ `
precision highp float;
uniform float uTime;
uniform vec2 uResolution;
uniform vec2 uPointer;
uniform float uScroll;
uniform float uReveal;
uniform vec3 uInk;
uniform vec3 uPaper;
uniform vec3 uAccent;
varying vec2 vUv;

float stroke(float x, float w) {
  return smoothstep(w, 0.0, abs(x));
}

float segment(vec2 p, vec2 a, vec2 b) {
  vec2 pa = p - a;
  vec2 ba = b - a;
  float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
  return length(pa - ba * h);
}

void main() {
  vec2 uv = vUv;
  float aspect = uResolution.x / max(1.0, uResolution.y);
  vec2 p = (uv - 0.5) * vec2(aspect, 1.0);
  float t = uTime;
  float drift = t * 0.035 + uScroll * 0.08;

  vec2 pointer = (uPointer - 0.5) * vec2(aspect, 1.0);
  float lens = smoothstep(0.30, 0.02, length(p - pointer));

  vec3 col = uPaper;
  float ink = 0.0;

  // Seven meridians, gently bowed; sharper inside the lens.
  for (int i = 0; i < 7; i++) {
    float fi = float(i);
    float x = mix(-0.62, 0.62, fi / 6.0);
    x += sin(uv.y * 4.4 + t * 0.22 + fi * 1.7) * 0.018;
    float w = 0.0017 + lens * 0.0011;
    ink += stroke(uv.x - 0.5 - x, w) * (0.42 + lens * 0.5);
  }

  // Latitudes drift upward with time and scroll.
  float lat = abs(fract(uv.y * 8.0 - drift * 1.8) - 0.5);
  ink += smoothstep(0.016, 0.0, lat) * 0.15;

  vec2 n0 = vec2(-0.34, 0.12);
  vec2 n1 = vec2(0.02, -0.10);
  vec2 n2 = vec2(0.36, 0.06);
  vec2 n3 = vec2(0.30, -0.22);

  // Pulses travel from the field into the nodes.
  for (int i = 0; i < 4; i++) {
    float fi = float(i);
    vec2 from = vec2(mix(-0.5, 0.4, fi / 3.0), mix(0.30, -0.30, fi / 3.0));
    vec2 to = n0;
    if (i == 1) to = n1;
    if (i == 2) to = n2;
    if (i == 3) to = n3;
    float k = fract(t * 0.085 + fi * 0.27);
    vec2 pos = mix(from, to, smoothstep(0.0, 1.0, k));
    pos.y += sin(k * 6.2831 + fi) * 0.012;
    vec2 prev = mix(from, to, smoothstep(0.0, 1.0, max(0.0, k - 0.06)));
    prev.y += sin(max(0.0, k - 0.06) * 6.2831 + fi) * 0.012;
    float trail = segment(p, prev, pos);
    float d = length(p - pos);
    float fade = 1.0 - smoothstep(0.82, 1.0, k);
    col = mix(col, uAccent, smoothstep(0.0045, 0.0, trail) * 0.55 * fade * uReveal);
    col = mix(col, uAccent, smoothstep(0.011, 0.0, d) * 0.9 * fade * uReveal);
    ink += smoothstep(0.02, 0.0, d) * 0.06;
  }

  // Nodes: four decisions, fixed in the frame.
  float d0 = length(p - n0);
  float d1 = length(p - n1);
  float d2 = length(p - n2);
  float d3 = length(p - n3);
  ink += smoothstep(0.013, 0.0, min(min(d0, d1), min(d2, d3))) * (0.75 + lens * 0.25);
  ink += smoothstep(0.11, 0.0, min(min(d0, d1), min(d2, d3))) * 0.05 * lens;

  // The trail is faint in the field and fully legible inside the lens.
  float trace = segment(p, n0, n1);
  trace = min(trace, segment(p, n1, n2));
  trace = min(trace, segment(p, n2, n3));
  ink += smoothstep(0.0026, 0.0, trace) * (0.10 + lens * 0.75);
  col = mix(col, uAccent, smoothstep(0.0045, 0.0, trace) * (0.18 + lens * 0.5));

  // The decision node is the one accent mark in the drawing.
  float node = smoothstep(0.018, 0.0, d3);
  col = mix(col, uAccent, node * 0.85 * uReveal);

  // Lens edge.
  float ring = abs(length(p - pointer) - 0.155);
  ink += smoothstep(0.0014, 0.0, ring) * 0.22;

  col = mix(col, uInk, clamp(ink, 0.0, 0.85) * uReveal);
  gl_FragColor = vec4(col, 1.0);
}
`

function toRgb(value: string): [number, number, number] {
  const v = value.trim()
  if (v.startsWith('#')) {
    const hex = v.length === 4 ? v.slice(1).replace(/./g, (c) => c + c) : v.slice(1)
    const n = Number.parseInt(hex.slice(0, 6), 16)
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]
  }
  const parts = v.match(/[\d.]+/g) ?? ['255', '255', '255']
  return [Number(parts[0]) / 255, Number(parts[1]) / 255, Number(parts[2]) / 255]
}

function cssColor(name: string, fallback: string): [number, number, number] {
  const raw = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return toRgb(raw || fallback)
}

/** WebGL hero. Falls back through `onFail` when the context cannot start. */
export default function LineageCanvas({ onFail }: { onFail: () => void }) {
  const host = useRef<HTMLDivElement>(null)
  const onFailRef = useRef(onFail)
  onFailRef.current = onFail

  useEffect(() => {
    const el = host.current
    if (!el) return
    let renderer: Renderer | null = null
    let program: Program | null = null
    let raf = 0
    let disposed = false
    let visible = true
    let failing = false
    const pointer = { x: 2, y: 2 }
    const pointerTarget = { x: 2, y: 2 }
    let reveal = 0

    const fail = () => {
      if (failing || disposed) return
      failing = true
      onFailRef.current()
    }

    try {
      renderer = new Renderer({ dpr: Math.min(1.5, window.devicePixelRatio || 1), alpha: false, antialias: true })
    } catch {
      fail()
      return
    }

    const gl = renderer.gl
    gl.canvas.setAttribute('aria-hidden', 'true')
    gl.canvas.style.width = '100%'
    gl.canvas.style.height = '100%'
    gl.canvas.style.display = 'block'
    el.appendChild(gl.canvas)

    const onLost = (event: Event) => {
      event.preventDefault()
      fail()
    }
    gl.canvas.addEventListener('webglcontextlost', onLost)

    const resize = () => {
      if (!renderer) return
      const w = Math.max(1, el.clientWidth)
      const h = Math.max(1, el.clientHeight)
      renderer.setSize(w, h)
      if (program) program.uniforms.uResolution.value = [w, h]
    }

    const onPointer = (event: PointerEvent) => {
      const r = el.getBoundingClientRect()
      pointerTarget.x = (event.clientX - r.left) / r.width
      pointerTarget.y = 1 - (event.clientY - r.top) / r.height
    }
    const onLeave = () => {
      pointerTarget.x = 2
      pointerTarget.y = 2
    }
    el.addEventListener('pointermove', onPointer)
    el.addEventListener('pointerleave', onLeave)

    const ro = new ResizeObserver(resize)
    ro.observe(el)
    resize()

    try {
      program = new Program(gl, {
        vertex,
        fragment,
        uniforms: {
          uTime: { value: 0 },
          uResolution: { value: [el.clientWidth, el.clientHeight] },
          uPointer: { value: [2, 2] },
          uScroll: { value: 0 },
          uReveal: { value: 0 },
          uInk: { value: cssColor('--fg', '#30231e') },
          uPaper: { value: cssColor('--paper', '#f5efdf') },
          uAccent: { value: cssColor('--blue', '#2b3fd6') },
        },
      })
    } catch {
      fail()
      return
    }

    const mesh = new Mesh(gl, { geometry: new Triangle(gl), program })

    const setTheme = () => {
      if (!program) return
      program.uniforms.uInk.value = cssColor('--fg', '#30231e')
      program.uniforms.uPaper.value = cssColor('--paper', '#f5efdf')
      program.uniforms.uAccent.value = cssColor('--blue', '#2b3fd6')
    }
    const themeObserver = new MutationObserver(setTheme)
    themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })

    const io = new IntersectionObserver(([entry]) => {
      visible = entry?.isIntersecting ?? true
    })
    io.observe(el)

    const start = performance.now()

    const frame = (now: number) => {
      if (disposed || !renderer || !program) return
      raf = requestAnimationFrame(frame)
      if (!visible || document.visibilityState === 'hidden') return

      pointer.x += (pointerTarget.x - pointer.x) * 0.08
      pointer.y += (pointerTarget.y - pointer.y) * 0.08

      reveal = Math.min(1, (now - start) / 1200)
      program.uniforms.uTime.value = (now - start) / 1000
      program.uniforms.uPointer.value = [pointer.x, pointer.y]
      program.uniforms.uScroll.value = Math.min(1.4, window.scrollY / Math.max(1, window.innerHeight))
      program.uniforms.uReveal.value = reveal
      renderer.render({ scene: mesh })

      if (!gl.canvas.dataset.ready) {
        gl.canvas.dataset.ready = 'true'
        gl.canvas.dataset.frames = '1'
      } else {
        gl.canvas.dataset.frames = String(Number(gl.canvas.dataset.frames ?? 0) + 1)
      }
    }
    raf = requestAnimationFrame(frame)

    return () => {
      disposed = true
      cancelAnimationFrame(raf)
      themeObserver.disconnect()
      io.disconnect()
      ro.disconnect()
      gl.canvas.removeEventListener('webglcontextlost', onLost)
      el.removeEventListener('pointermove', onPointer)
      el.removeEventListener('pointerleave', onLeave)
      program?.remove?.()
      gl.getExtension('WEBGL_lose_context')?.loseContext()
      if (gl.canvas.parentElement === el) el.removeChild(gl.canvas)
      renderer = null
    }
  }, [])

  return <div ref={host} data-lineage-canvas className="absolute inset-0" />
}
