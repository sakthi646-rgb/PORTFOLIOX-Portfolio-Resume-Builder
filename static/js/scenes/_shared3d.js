import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export { THREE, OrbitControls, GLTFLoader };

const QUALITY_KEY = 'px-gfx-quality';

export function isWebGLSupported() {
    try {
        const c = document.createElement('canvas');
        return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')));
    } catch (e) {
        return false;
    }
}

export function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function getGraphicsQuality() {
    if (window.PXUtils && typeof window.PXUtils.detectDefaultQuality === 'function') {
        return window.PXUtils.detectDefaultQuality();
    }
    const saved = localStorage.getItem(QUALITY_KEY);
    if (saved && ['LOW', 'MEDIUM', 'HIGH', 'ULTRA'].includes(saved)) return saved;
    return 'HIGH';
}

export function setGraphicsQuality(level) {
    if (['LOW', 'MEDIUM', 'HIGH', 'ULTRA'].includes(level)) {
        localStorage.setItem(QUALITY_KEY, level);
    }
}

export function getQualityConfig(level = getGraphicsQuality()) {
    switch (level) {
        case 'LOW':
            return { level: 'LOW', dprCap: 1.0, particleScale: 0.35, shadows: false, shadowSize: 512, enableEnv: false, enableBloom: false, enableGrading: false, antialias: false };
        case 'MEDIUM':
            return { level: 'MEDIUM', dprCap: 1.5, particleScale: 0.65, shadows: true, shadowSize: 512, enableEnv: true, enableBloom: false, enableGrading: false, antialias: true };
        case 'ULTRA':
            return { level: 'ULTRA', dprCap: 2.0, particleScale: 1.25, shadows: true, shadowSize: 2048, enableEnv: true, enableBloom: true, enableGrading: true, antialias: true };
        case 'HIGH':
        default:
            return { level: 'HIGH', dprCap: 2.0, particleScale: 1.0, shadows: true, shadowSize: 1024, enableEnv: true, enableBloom: false, enableGrading: true, antialias: true };
    }
}

export function createRenderer(canvas, stageEl, { shadows = false, quality = getQualityConfig() } = {}) {
    const renderer = new THREE.WebGLRenderer({
        canvas,
        alpha: true,
        antialias: quality.antialias && window.innerWidth >= 480,
        powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, quality.dprCap));
    const w = Math.max(240, stageEl.clientWidth || 800);
    const h = Math.max(220, stageEl.clientHeight || 420);
    renderer.setSize(w, h, false);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    if (shadows && quality.shadows) {
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    }
    return renderer;
}

const BloodGradeShader = {
    uniforms: {
        tDiffuse: { value: null },
        uVignette: { value: 0.42 },
    },
    vertexShader: `
        varying vec2 vUv;
        void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
    `,
    fragmentShader: `
        uniform sampler2D tDiffuse;
        uniform float uVignette;
        varying vec2 vUv;
        void main() {
            vec4 tex = texture2D(tDiffuse, vUv);
            float dist = distance(vUv, vec2(0.5));
            float vig = smoothstep(0.88, 0.25, dist * (1.0 + uVignette));
            vec3 graded = tex.rgb;
            graded.r *= 1.05;
            graded.b *= 0.94;
            graded = mix(graded * 0.65, graded, vig);
            gl_FragColor = vec4(graded, tex.a);
        }
    `,
};

export function createRenderPipeline(renderer, scene, camera, stageEl, quality = getGraphicsQuality()) {
    const cfg = typeof quality === 'string' ? getQualityConfig(quality) : quality;
    if (!cfg.enableBloom && !cfg.enableGrading) {
        return {
            render: () => renderer.render(scene, camera),
            resize: () => {},
            dispose: () => {},
        };
    }

    const w = Math.max(240, stageEl.clientWidth || 800);
    const h = Math.max(220, stageEl.clientHeight || 420);
    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    if (cfg.enableBloom) {
        composer.addPass(new UnrealBloomPass(new THREE.Vector2(w, h), 0.34, 0.45, 0.72));
    }
    if (cfg.enableGrading) {
        composer.addPass(new ShaderPass(BloodGradeShader));
    }
    composer.addPass(new OutputPass());

    return {
        render: () => composer.render(),
        resize: (nw, nh) => composer.setSize(nw, nh),
        dispose: () => composer.dispose(),
    };
}

export function applyRoomEnvironment(renderer, scene, intensity = 0.75, quality = getQualityConfig()) {
    if (!quality.enableEnv) return () => {};
    const pmrem = new THREE.PMREMGenerator(renderer);
    const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = envTex;
    if ('environmentIntensity' in scene) scene.environmentIntensity = intensity;
    return () => {
        envTex.dispose();
        pmrem.dispose();
    };
}

export function createLoadingReporter(stageEl) {
    const overlay = stageEl.querySelector('.pt-3d-loader');
    const bar = stageEl.querySelector('.pt-3d-loader-bar');
    const pctText = stageEl.querySelector('.pt-3d-loader-pct');

    const setProgress = (pct) => {
        const clamped = Math.max(0, Math.min(100, Math.round(pct)));
        if (bar) bar.style.width = `${clamped}%`;
        if (pctText) pctText.textContent = `${clamped}%`;
    };

    const finish = () => {
        setProgress(100);
        if (overlay) setTimeout(() => overlay.classList.add('is-loaded'), 180);
    };

    return { setProgress, finish };
}

export function loadGlbAsset(url, reporter, startPct = 20, endPct = 90) {
    return new Promise((resolve, reject) => {
        const loader = new GLTFLoader();
        loader.load(
            url,
            (gltf) => { reporter.setProgress(endPct); resolve(gltf); },
            (xhr) => {
                if (xhr && xhr.total) {
                    reporter.setProgress(startPct + (xhr.loaded / xhr.total) * (endPct - startPct));
                }
            },
            (err) => reject(err)
        );
    });
}

export function addContactShadow(parent, radius = 1.6, y = -0.95) {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(64, 64, 8, 64, 64, 62);
    g.addColorStop(0, 'rgba(0,0,0,0.88)');
    g.addColorStop(0.6, 'rgba(0,0,0,0.35)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c);
    const plane = new THREE.Mesh(
        new THREE.PlaneGeometry(radius * 2, radius * 2),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false })
    );
    plane.rotation.x = -Math.PI / 2;
    plane.position.y = y;
    parent.add(plane);
    return plane;
}

/**
 * GSAP ScrollTrigger Cinematic Scroll System + Keyboard Navigation + Skip Animation.
 */
export function initCinematicScroll(rootEl, camera, defaultZ = 4.5, onSkip = null) {
    const cleanups = [];
    const sections = Array.from(rootEl.querySelectorAll('.pt-section'));

    if (window.gsap && window.ScrollTrigger && !prefersReducedMotion()) {
        window.gsap.registerPlugin(window.ScrollTrigger);

        // Camera glides smoothly deeper on scroll down, pulls back on scroll up
        const stCam = window.gsap.to(camera.position, {
            z: Math.max(2.2, defaultZ - 1.35),
            scrollTrigger: {
                trigger: rootEl,
                start: 'top top',
                end: 'bottom bottom',
                scrub: 1.15,
            },
        });
        cleanups.push(() => { if (stCam.scrollTrigger) stCam.scrollTrigger.kill(); stCam.kill(); });

        sections.forEach((sec) => {
            const tween = window.gsap.from(sec, {
                y: 26,
                opacity: 0,
                duration: 0.65,
                ease: 'power2.out',
                clearProps: 'transform,opacity',
                scrollTrigger: { trigger: sec, start: 'top 88%', once: true },
            });
            cleanups.push(() => { if (tween.scrollTrigger) tween.scrollTrigger.kill(); tween.kill(); });
        });
    }

    // Keyboard navigation (ArrowUp/ArrowDown or PageUp/PageDown between sections)
    let activeIdx = 0;
    const onKeyDown = (e) => {
        if (!sections.length || ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) return;
        if (e.key === 'PageDown' || (e.altKey && e.key === 'ArrowDown')) {
            e.preventDefault();
            activeIdx = Math.min(sections.length - 1, activeIdx + 1);
            sections[activeIdx].scrollIntoView({ behavior: 'smooth', block: 'start' });
        } else if (e.key === 'PageUp' || (e.altKey && e.key === 'ArrowUp')) {
            e.preventDefault();
            activeIdx = Math.max(0, activeIdx - 1);
            sections[activeIdx].scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    };
    window.addEventListener('keydown', onKeyDown);
    cleanups.push(() => window.removeEventListener('keydown', onKeyDown));

    // Skip Animation button
    rootEl.querySelectorAll('[data-skip-3d-anim]').forEach((btn) => {
        const handler = () => {
            if (window.gsap) window.gsap.globalTimeline.progress(1);
            sections.forEach((s) => { s.style.opacity = '1'; s.style.transform = 'none'; });
            if (typeof onSkip === 'function') onSkip();
            btn.textContent = 'Animations Skipped';
            btn.disabled = true;
        };
        btn.addEventListener('click', handler);
        cleanups.push(() => btn.removeEventListener('click', handler));
    });

    return () => cleanups.forEach((fn) => { try { fn(); } catch (e) {} });
}

/**
 * Optional Muted-by-Default Procedural Dark Ambient Soundscape (Web Audio API, zero external assets).
 */
export function initAmbientAudioToggle(rootEl) {
    let audioCtx = null;
    let masterGain = null;
    let isMuted = true;
    const oscs = [];

    const toggleBtn = rootEl.querySelector('[data-ambient-audio-toggle]');
    if (!toggleBtn) return () => {};

    const onClick = () => {
        try {
            if (!audioCtx) {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (!AudioCtx) return;
                audioCtx = new AudioCtx();
                masterGain = audioCtx.createGain();
                masterGain.gain.value = 0;

                const filter = audioCtx.createBiquadFilter();
                filter.type = 'lowpass';
                filter.frequency.value = 260;

                [55, 82.41, 110].forEach((freq, idx) => {
                    const osc = audioCtx.createOscillator();
                    osc.type = idx === 0 ? 'sine' : 'triangle';
                    osc.frequency.value = freq;
                    const g = audioCtx.createGain();
                    g.gain.value = idx === 0 ? 0.25 : 0.08;
                    osc.connect(g);
                    g.connect(filter);
                    osc.start();
                    oscs.push(osc);
                });

                filter.connect(masterGain);
                masterGain.connect(audioCtx.destination);
            }

            if (audioCtx.state === 'suspended') audioCtx.resume();
            isMuted = !isMuted;
            masterGain.gain.setTargetAtTime(isMuted ? 0 : 0.14, audioCtx.currentTime, 0.25);
            toggleBtn.innerHTML = isMuted
                ? '<i class="bi bi-volume-mute"></i> Audio: Muted'
                : '<i class="bi bi-volume-up"></i> Audio: On';
        } catch (e) {}
    };

    toggleBtn.addEventListener('click', onClick);
    return () => {
        toggleBtn.removeEventListener('click', onClick);
        oscs.forEach((o) => { try { o.stop(); } catch (e) {} });
        if (audioCtx) { try { audioCtx.close(); } catch (e) {} }
    };
}

/**
 * Sample glyph points from an HTML5 canvas to form a glowing 3D particle name cloud.
 */
export function createNameParticleCloud(text, colorHex = 0xFF1525) {
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 128;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, 512, 128);
    ctx.fillStyle = '#FFF';
    ctx.font = 'bold 68px Space Grotesk, Poppins, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText((text || 'PORTFOLIOX').slice(0, 16).toUpperCase(), 256, 64);

    const data = ctx.getImageData(0, 0, 512, 128).data;
    const pts = [];
    for (let y = 0; y < 128; y += 4) {
        for (let x = 0; x < 512; x += 4) {
            if (data[(y * 512 + x) * 4] > 128) {
                pts.push((x - 256) * 0.011, (64 - y) * 0.011 + 1.05, (Math.random() - 0.5) * 0.15);
            }
        }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    const mat = new THREE.PointsMaterial({ color: colorHex, size: 0.05, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false });
    return new THREE.Points(geo, mat);
}

/* ==========================================================================
   Procedural PBR Maps & Textures
   ========================================================================== */
export function createNoiseBumpMap(size = 128, contrast = 40) {
    const c = document.createElement('canvas');
    c.width = size;
    c.height = size;
    const ctx = c.getContext('2d');
    const img = ctx.createImageData(size, size);
    for (let i = 0; i < img.data.length; i += 4) {
        const v = 128 + (Math.random() - 0.5) * contrast;
        img.data[i] = v; img.data[i + 1] = v; img.data[i + 2] = v; img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    return tex;
}

export function createWoodTextures() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#24140e';
    ctx.fillRect(0, 0, 256, 256);
    for (let y = 0; y < 256; y += 3) {
        ctx.fillStyle = y % 6 === 0 ? 'rgba(15, 7, 4, 0.45)' : 'rgba(62, 34, 22, 0.3)';
        ctx.fillRect(0, y, 256, 2);
    }
    const map = new THREE.CanvasTexture(c);
    map.colorSpace = THREE.SRGBColorSpace;
    return { map, bump: createNoiseBumpMap(128, 30) };
}

export function createMarbleTextures() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#070708';
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = 'rgba(184, 0, 0, 0.28)';
    ctx.lineWidth = 1.4;
    for (let v = 0; v < 12; v++) {
        ctx.beginPath();
        let x = Math.random() * 256;
        let y = 0;
        ctx.moveTo(x, y);
        for (let s = 0; s < 10; s++) {
            x += (Math.random() - 0.45) * 40;
            y += 26;
            ctx.lineTo(x, y);
        }
        ctx.stroke();
    }
    const map = new THREE.CanvasTexture(c);
    map.colorSpace = THREE.SRGBColorSpace;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    return { map, rough: createNoiseBumpMap(128, 22) };
}

export function createPlanetTexture(baseHex = '#1a0608', bandHex = '#B80000') {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 128;
    const ctx = c.getContext('2d');
    const grad = ctx.createLinearGradient(0, 0, 0, 128);
    grad.addColorStop(0, baseHex);
    grad.addColorStop(0.35, bandHex);
    grad.addColorStop(0.55, baseHex);
    grad.addColorStop(0.75, bandHex);
    grad.addColorStop(1, baseHex);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 256, 128);
    for (let i = 0; i < 45; i++) {
        ctx.fillStyle = 'rgba(255,21,37,0.14)';
        ctx.beginPath();
        ctx.arc(Math.random() * 256, Math.random() * 128, 2 + Math.random() * 7, 0, Math.PI * 2);
        ctx.fill();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function createNebulaTexture() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(128, 128, 10, 128, 128, 128);
    g.addColorStop(0, 'rgba(255, 21, 37, 0.35)');
    g.addColorStop(0.45, 'rgba(120, 0, 0, 0.18)');
    g.addColorStop(1, 'rgba(2, 2, 2, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function createMathHologramTexture(formula = '∇L(θ) = -∑ y·log(ŷ)', sub = 'NEURAL TENSOR') {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 128;
    const ctx = c.getContext('2d');
    ctx.fillStyle = 'rgba(10, 2, 3, 0.88)';
    ctx.fillRect(0, 0, 256, 128);
    ctx.strokeStyle = '#FF1525';
    ctx.lineWidth = 3;
    ctx.strokeRect(4, 4, 248, 120);
    ctx.fillStyle = '#A3A3A3';
    ctx.font = '600 14px JetBrains Mono, monospace';
    ctx.fillText(sub, 16, 28);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 20px JetBrains Mono, monospace';
    ctx.fillText(formula, 16, 62);
    ctx.strokeStyle = '#FF1525';
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let x = 16; x < 240; x += 6) {
        const y = 98 + Math.sin(x * 0.08) * 14 * Math.cos(x * 0.03);
        if (x === 16) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function createCityWindowTexture() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 160;
    const ctx = c.getContext('2d');
    const sky = ctx.createLinearGradient(0, 0, 0, 160);
    sky.addColorStop(0, '#020205'); sky.addColorStop(1, '#1a0205');
    ctx.fillStyle = sky; ctx.fillRect(0, 0, 256, 160);
    for (let b = 0; b < 11; b++) {
        const bw = 18 + (b % 3) * 8;
        const bh = 45 + ((b * 29) % 85);
        const bx = b * 23;
        ctx.fillStyle = '#070709';
        ctx.fillRect(bx, 160 - bh, bw, bh);
        for (let wy = 160 - bh + 8; wy < 152; wy += 9) {
            for (let wx = bx + 4; wx < bx + bw - 4; wx += 6) {
                if ((wx + wy) % 3 === 0) {
                    ctx.fillStyle = (wx % 2 === 0) ? '#FF1525' : '#A3A3A3';
                    ctx.fillRect(wx, wy, 3, 4);
                }
            }
        }
    }
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function createCircuitTexture() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#050505'; ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = '#780000'; ctx.lineWidth = 2;
    for (let i = 16; i < 256; i += 24) {
        ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(i, i); ctx.lineTo(i + 20, i + 20); ctx.lineTo(256, i + 20); ctx.stroke();
        ctx.fillStyle = '#FF1525'; ctx.beginPath(); ctx.arc(i, i, 3, 0, Math.PI * 2); ctx.fill();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    return tex;
}

export function createTextBadgeTexture(label, accent = '#FF1525', bg = '#060606') {
    const canvas = document.createElement('canvas');
    canvas.width = 256; canvas.height = 96;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = bg; ctx.fillRect(0, 0, 256, 96);
    ctx.strokeStyle = accent; ctx.lineWidth = 4; ctx.strokeRect(4, 4, 248, 88);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 26px Space Grotesk, Poppins, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(label.slice(0, 15), 128, 48);
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function createProjectArtTexture(title, techs = [], accent = '#FF1525', secondary = '#350000') {
    const canvas = document.createElement('canvas');
    canvas.width = 512; canvas.height = 340;
    const ctx = canvas.getContext('2d');
    const grad = ctx.createLinearGradient(0, 0, 512, 340);
    grad.addColorStop(0, '#020202'); grad.addColorStop(0.55, '#190204'); grad.addColorStop(1, secondary);
    ctx.fillStyle = grad; ctx.fillRect(0, 0, 512, 340);
    ctx.strokeStyle = 'rgba(255, 21, 37, 0.45)'; ctx.lineWidth = 3; ctx.strokeRect(14, 14, 484, 312);
    ctx.fillStyle = accent; ctx.beginPath(); ctx.arc(415, 92, 54, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#FFFFFF'; ctx.font = 'bold 30px Space Grotesk, Poppins, sans-serif';
    const words = (title || 'Project Showcase').split(' ');
    let line = '', y = 125;
    words.forEach((w) => {
        const test = line ? `${line} ${w}` : w;
        if (ctx.measureText(test).width > 330) { ctx.fillText(line, 36, y); line = w; y += 38; } else { line = test; }
    });
    if (line) ctx.fillText(line, 36, y);
    ctx.fillStyle = '#A3A3A3'; ctx.font = '500 20px Inter, sans-serif';
    ctx.fillText(techs.slice(0, 3).join('  ·  ') || 'Blood Black Showcase', 36, 286);
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
}

export function disposeThreeScene({ renderer, scene, controls, pipeline, extraDisposables = [] }) {
    if (controls && typeof controls.dispose === 'function') controls.dispose();
    if (pipeline && typeof pipeline.dispose === 'function') pipeline.dispose();
    extraDisposables.forEach((fn) => { try { fn(); } catch (e) {} });
    if (scene) {
        scene.traverse((obj) => {
            if (obj.geometry) obj.geometry.dispose();
            if (obj.material) {
                const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
                mats.forEach((m) => {
                    Object.values(m).forEach((val) => { if (val && typeof val.dispose === 'function') val.dispose(); });
                    m.dispose();
                });
            }
        });
    }
    if (renderer) renderer.dispose();
}

export function startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, onFrame) {
    let rafId = null;
    let lastTime = performance.now();
    let elapsed = 0;

    const resize = () => {
        const w = Math.max(240, stageEl.clientWidth || 800);
        const h = Math.max(220, stageEl.clientHeight || 420);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
        if (pipeline && typeof pipeline.resize === 'function') pipeline.resize(w, h);
    };

    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null;
    if (ro) ro.observe(stageEl);
    window.addEventListener('resize', resize);

    const tick = (now) => {
        if (document.hidden) { rafId = null; return; }
        const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
        lastTime = now;
        elapsed += dt;
        onFrame(elapsed, dt);
        rafId = requestAnimationFrame(tick);
    };

    const onVisibility = () => {
        if (!document.hidden && !rafId) {
            lastTime = performance.now();
            rafId = requestAnimationFrame(tick);
        }
    };
    document.addEventListener('visibilitychange', onVisibility);
    rafId = requestAnimationFrame(tick);

    return () => {
        if (rafId) cancelAnimationFrame(rafId);
        if (ro) ro.disconnect();
        window.removeEventListener('resize', resize);
        document.removeEventListener('visibilitychange', onVisibility);
    };
}
