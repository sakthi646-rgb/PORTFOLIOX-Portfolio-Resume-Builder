(function () {
    const THEME_KEY = 'px-theme';
    const CURSOR_KEY = 'px-blood-cursor';
    const QUALITY_KEY = 'px-gfx-quality';
    const INTRO_KEY = 'px_blood_intro_done';
    const root = document.documentElement;
    const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const isCoarsePointer = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;

    function detectDefaultQuality() {
        const saved = localStorage.getItem(QUALITY_KEY);
        if (saved && ['LOW', 'MEDIUM', 'HIGH', 'ULTRA'].includes(saved)) return saved;
        const cores = navigator.hardwareConcurrency || 4;
        const mem = navigator.deviceMemory || 4;
        if (isCoarsePointer || cores <= 2 || mem <= 2) return 'LOW';
        if (cores <= 4 || mem <= 4) return 'MEDIUM';
        if (cores >= 8 && mem >= 8) return 'ULTRA';
        return 'HIGH';
    }

    function applyTheme(theme) {
        root.setAttribute('data-theme', theme);
        root.setAttribute('data-bs-theme', theme);
        document.querySelectorAll('[data-theme-icon]').forEach((icon) => {
            icon.className = theme === 'light' ? 'bi bi-moon-stars' : 'bi bi-sun';
        });
        window.dispatchEvent(new CustomEvent('px:themechange', { detail: { theme } }));
    }

    const savedTheme = localStorage.getItem(THEME_KEY) || 'dark';
    applyTheme(savedTheme);

    /**
     * 0–4s Cinematic Session Intro:
     *   0-1s: Floating crimson droplets on #020202
     *   1-2s: Droplets converge & merge into metallic X symbol
     *   2-3s: Reveal PORTFOLIOX typography with red reflections
     *   3-4s: Smooth transition into the page
     */
    function initIntroOverlay() {
        const overlay = document.getElementById('pxIntroOverlay');
        const skipBtn = document.getElementById('pxSkipIntroBtn');
        const emblem = document.getElementById('pxIntroEmblem');
        const wordmark = document.getElementById('pxIntroWordmark');
        const dropCanvas = document.getElementById('pxIntroDroplets');
        if (!overlay) return;

        let done = false;
        let rafId = null;

        const dismiss = () => {
            if (done) return;
            done = true;
            if (rafId) cancelAnimationFrame(rafId);
            sessionStorage.setItem(INTRO_KEY, '1');
            overlay.classList.add('is-hidden');
            setTimeout(() => { overlay.style.display = 'none'; }, 620);
        };

        if (prefersReducedMotion || sessionStorage.getItem(INTRO_KEY) === '1') {
            overlay.style.display = 'none';
            return;
        }

        if (skipBtn) skipBtn.addEventListener('click', dismiss);

        if (dropCanvas) {
            const ctx = dropCanvas.getContext('2d');
            dropCanvas.width = window.innerWidth;
            dropCanvas.height = window.innerHeight;
            const cx = dropCanvas.width / 2;
            const cy = dropCanvas.height / 2 - 20;
            const drops = Array.from({ length: 28 }, (_, i) => {
                const ang = (i / 28) * Math.PI * 2;
                const dist = 140 + Math.random() * 240;
                return {
                    sx: cx + Math.cos(ang) * dist,
                    sy: cy + Math.sin(ang) * dist,
                    r: 4 + Math.random() * 9,
                    phase: Math.random() * 6.28,
                };
            });

            const start = performance.now();
            const animateDroplets = (now) => {
                if (done) return;
                const elapsed = (now - start) / 1000;
                ctx.clearRect(0, 0, dropCanvas.width, dropCanvas.height);

                // Merge factor ramps from 0 (at 0.8s) to 1 (at 1.9s)
                const mergeT = Math.max(0, Math.min(1, (elapsed - 0.85) / 1.05));
                const ease = mergeT * mergeT * (3 - 2 * mergeT);

                drops.forEach((d) => {
                    const floatX = Math.sin(elapsed * 2.2 + d.phase) * 14 * (1 - ease);
                    const floatY = Math.cos(elapsed * 1.9 + d.phase) * 14 * (1 - ease);
                    const x = d.sx + (cx - d.sx) * ease + floatX;
                    const y = d.sy + (cy - d.sy) * ease + floatY;
                    const rad = d.r * (1 - ease * 0.65);

                    const g = ctx.createRadialGradient(x - rad * 0.25, y - rad * 0.25, 1, x, y, rad * 1.8);
                    g.addColorStop(0, '#FF1525');
                    g.addColorStop(0.55, '#B80000');
                    g.addColorStop(1, 'rgba(53,0,0,0)');
                    ctx.beginPath();
                    ctx.arc(x, y, rad * 1.6, 0, Math.PI * 2);
                    ctx.fillStyle = g;
                    ctx.fill();
                });

                if (elapsed < 3.6) rafId = requestAnimationFrame(animateDroplets);
            };
            rafId = requestAnimationFrame(animateDroplets);
        }

        setTimeout(() => { if (emblem) emblem.classList.add('is-merged'); }, 1050);
        setTimeout(() => { if (wordmark) wordmark.classList.add('is-revealed'); }, 2000);
        setTimeout(dismiss, 3600);
    }

    function initIcons() {
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
            window.lucide.createIcons();
        }
    }

    function initGsapAnimations() {
        if (prefersReducedMotion || !window.gsap) return;
        if (window.ScrollTrigger) {
            window.gsap.registerPlugin(window.ScrollTrigger);
        }

        const heroReveals = document.querySelectorAll('.px-hero-reveal');
        if (heroReveals.length) {
            window.gsap.from(heroReveals, {
                y: 18,
                opacity: 0,
                duration: 0.68,
                stagger: 0.07,
                ease: 'power3.out',
                clearProps: 'transform,opacity',
            });
        }

        document.querySelectorAll('.px-reveal').forEach((el) => {
            if (!window.ScrollTrigger) return;
            window.gsap.from(el, {
                y: 22,
                opacity: 0,
                duration: 0.6,
                ease: 'power2.out',
                clearProps: 'transform,opacity',
                scrollTrigger: { trigger: el, start: 'top 88%', once: true },
            });
        });

        document.querySelectorAll('[data-countup]').forEach((el) => {
            const target = parseInt(el.getAttribute('data-countup') || '0', 10);
            const suffix = el.getAttribute('data-countup-suffix') || '';
            if (isNaN(target)) return;
            const counter = { val: 0 };
            window.gsap.to(counter, {
                val: target,
                duration: 0.85,
                ease: 'power2.out',
                onUpdate: () => { el.textContent = Math.round(counter.val) + suffix; },
            });
        });
    }

    function initMagneticButtons() {
        if (prefersReducedMotion || isCoarsePointer) return;
        document.querySelectorAll('.px-magnetic').forEach((btn) => {
            btn.addEventListener('mousemove', (e) => {
                const rect = btn.getBoundingClientRect();
                const dx = (e.clientX - rect.left - rect.width / 2) * 0.2;
                const dy = (e.clientY - rect.top - rect.height / 2) * 0.2;
                btn.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`;
            });
            btn.addEventListener('mouseleave', () => { btn.style.transform = 'translate3d(0, 0, 0)'; });
        });
    }

    function initBloodCursor() {
        const canvas = document.getElementById('pxCursorCanvas');
        const dot = document.getElementById('pxCursorDot');
        const ring = document.getElementById('pxCursorRing');
        if (!canvas || !dot || !ring || prefersReducedMotion || isCoarsePointer) return;

        let enabled = localStorage.getItem(CURSOR_KEY) !== 'off';
        const ctx = canvas.getContext('2d');
        const syncCursorState = () => {
            document.body.classList.toggle('px-cursor-enabled', enabled);
            document.querySelectorAll('[data-cursor-toggle]').forEach((btn) => {
                btn.setAttribute('aria-pressed', enabled ? 'true' : 'false');
                const label = btn.querySelector('[data-cursor-label]');
                if (label) label.textContent = enabled ? 'Cursor: On' : 'Cursor: Off';
            });
            if (!enabled && ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
        };

        const resize = () => {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
        };
        resize();
        window.addEventListener('resize', resize);

        let mx = -100, my = -100, rx = -100, ry = -100;
        const particles = [];
        const ripples = [];

        window.addEventListener('pointermove', (e) => {
            if (!enabled) return;
            mx = e.clientX;
            my = e.clientY;
            dot.style.left = `${mx}px`;
            dot.style.top = `${my}px`;
            particles.push({
                x: mx, y: my,
                vx: (Math.random() - 0.5) * 0.9,
                vy: (Math.random() - 0.5) * 0.9 + 0.35,
                r: 2 + Math.random() * 2.6,
                life: 1.0,
            });
            if (particles.length > 36) particles.shift();
            const hoverTarget = e.target && e.target.closest ? e.target.closest('a, button, .px-magnetic') : null;
            document.body.classList.toggle('px-cursor-hover', !!hoverTarget);
        }, { passive: true });

        window.addEventListener('pointerdown', (e) => {
            if (!enabled) return;
            ripples.push({ x: e.clientX, y: e.clientY, r: 4, life: 1.0 });
        }, { passive: true });

        let rafId = null;
        const render = () => {
            if (document.hidden) { rafId = null; return; }
            if (enabled && ctx) {
                rx += (mx - rx) * 0.22;
                ry += (my - ry) * 0.22;
                ring.style.left = `${rx}px`;
                ring.style.top = `${ry}px`;
                ctx.clearRect(0, 0, canvas.width, canvas.height);

                for (let i = particles.length - 1; i >= 0; i--) {
                    const p = particles[i];
                    p.x += p.vx;
                    p.y += p.vy;
                    p.life -= 0.055;
                    if (p.life <= 0) { particles.splice(i, 1); continue; }
                    ctx.beginPath();
                    ctx.arc(p.x, p.y, p.r * p.life, 0, Math.PI * 2);
                    ctx.fillStyle = `rgba(255, 21, 37, ${p.life * 0.55})`;
                    ctx.fill();
                }

                for (let i = ripples.length - 1; i >= 0; i--) {
                    const rp = ripples[i];
                    rp.r += 2.6;
                    rp.life -= 0.05;
                    if (rp.life <= 0) { ripples.splice(i, 1); continue; }
                    ctx.beginPath();
                    ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2);
                    ctx.strokeStyle = `rgba(255, 21, 37, ${rp.life * 0.7})`;
                    ctx.lineWidth = 1.6;
                    ctx.stroke();
                }
            }
            rafId = requestAnimationFrame(render);
        };

        document.addEventListener('visibilitychange', () => {
            if (!document.hidden && !rafId) rafId = requestAnimationFrame(render);
        });
        rafId = requestAnimationFrame(render);

        document.querySelectorAll('[data-cursor-toggle]').forEach((btn) => {
            btn.addEventListener('click', () => {
                enabled = !enabled;
                localStorage.setItem(CURSOR_KEY, enabled ? 'on' : 'off');
                syncCursorState();
            });
        });

        syncCursorState();
    }

    function isWebGLAvailable() {
        try {
            const c = document.createElement('canvas');
            return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')));
        } catch (e) {
            return false;
        }
    }

    /**
     * Cinematic Blood-Red Liquid VFX Simulation (Part 1):
     * - Starts as compact sphere, smoothly expands into twisting liquid ribbon
     * - Droplets separate from main body and merge back smoothly
     * - Responds to mouse tilt + GLSL click shockwave ripples
     */
    async function mountBloodLiquidCanvas(canvas) {
        if (!canvas || !isWebGLAvailable()) return;
        const wrap = canvas.parentElement;
        const quality = detectDefaultQuality();

        try {
            const THREE = await import('three');
            const { RoomEnvironment } = await import('three/addons/environments/RoomEnvironment.js');

            const renderer = new THREE.WebGLRenderer({
                canvas,
                alpha: true,
                antialias: quality !== 'LOW' && window.innerWidth >= 480,
                powerPreference: 'high-performance',
            });
            const dprCap = quality === 'LOW' ? 1 : (quality === 'MEDIUM' ? 1.5 : 2);
            renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, dprCap));
            renderer.setSize(wrap.clientWidth || 420, wrap.clientHeight || 250, false);
            renderer.toneMapping = THREE.ACESFilmicToneMapping;
            renderer.toneMappingExposure = 1.25;

            const scene = new THREE.Scene();
            const pmrem = new THREE.PMREMGenerator(renderer);
            scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

            const camera = new THREE.PerspectiveCamera(40, (wrap.clientWidth || 420) / (wrap.clientHeight || 250), 0.1, 40);
            camera.position.set(0.15, 0.1, 4.4);

            const keyLight = new THREE.PointLight(0xFF1525, 9.5, 18);
            keyLight.position.set(2.2, 2.5, 3.2);
            scene.add(keyLight);

            const rimLight = new THREE.PointLight(0xFFFFFF, 4.2, 16);
            rimLight.position.set(-2.6, 2.0, 2.5);
            scene.add(rimLight);

            const deepFill = new THREE.PointLight(0x350000, 6.0, 16);
            deepFill.position.set(0, -2.4, 1.5);
            scene.add(deepFill);

            const uTime = { value: 0 };
            const uMouse = { value: new THREE.Vector2(0, 0) };
            const uClickTime = { value: -10 };
            const uClickStrength = { value: 0 };

            const bloodMat = new THREE.MeshPhysicalMaterial({
                color: 0x780000,
                emissive: 0x260000,
                metalness: 0.14,
                roughness: 0.05,
                clearcoat: 1.0,
                clearcoatRoughness: 0.03,
                transmission: quality === 'LOW' ? 0 : 0.30,
                thickness: 1.8,
                ior: 1.42,
                reflectivity: 1.0,
            });

            bloodMat.onBeforeCompile = (shader) => {
                shader.uniforms.uTime = uTime;
                shader.uniforms.uMouse = uMouse;
                shader.uniforms.uClickTime = uClickTime;
                shader.uniforms.uClickStrength = uClickStrength;
                shader.vertexShader = `
                    uniform float uTime;
                    uniform vec2 uMouse;
                    uniform float uClickTime;
                    uniform float uClickStrength;
                ` + shader.vertexShader;
                shader.vertexShader = shader.vertexShader.replace(
                    '#include <begin_vertex>',
                    `
                    #include <begin_vertex>
                    float wave = sin(position.x * 2.6 + uTime * 1.3 + uMouse.x * 1.6)
                               * cos(position.y * 2.3 - uTime * 1.05 + uMouse.y * 1.6) * 0.17;
                    float age = max(0.0, uTime - uClickTime);
                    float shock = sin(length(position) * 8.0 - age * 12.0) * exp(-age * 2.5) * uClickStrength * 0.22;
                    transformed += normal * (wave + shock);
                    `
                );
            };

            const rig = new THREE.Group();
            scene.add(rig);

            // Start compact sphere that expands into flowing ribbon
            const coreSphere = new THREE.Mesh(new THREE.IcosahedronGeometry(0.68, 4), bloodMat);
            const ribbonSegs = quality === 'LOW' ? 84 : 160;
            const ribbonMesh = new THREE.Mesh(new THREE.TorusKnotGeometry(0.95, 0.27, ribbonSegs, 28, 2, 3), bloodMat);
            ribbonMesh.scale.set(0.01, 0.01, 0.01);
            rig.add(coreSphere, ribbonMesh);

            if (window.gsap && !prefersReducedMotion) {
                window.gsap.to(coreSphere.scale, { x: 0.45, y: 0.45, z: 0.45, duration: 2.0, delay: 0.4, ease: 'power2.inOut' });
                window.gsap.to(ribbonMesh.scale, { x: 1.24, y: 0.88, z: 0.92, duration: 2.2, delay: 0.35, ease: 'elastic.out(1, 0.65)' });
            } else {
                coreSphere.scale.setScalar(0.45);
                ribbonMesh.scale.set(1.24, 0.88, 0.92);
            }

            // Separating & re-merging glossy spherical droplets
            const dropCount = quality === 'LOW' ? 6 : 14;
            const dropGeo = new THREE.SphereGeometry(0.11, 20, 20);
            const droplets = [];
            for (let i = 0; i < dropCount; i++) {
                const d = new THREE.Mesh(dropGeo, bloodMat);
                d.scale.setScalar(0.45 + (i % 4) * 0.24);
                d.userData = {
                    angle: (i / dropCount) * Math.PI * 2,
                    phase: i * 0.7,
                    yBase: ((i % 5) - 2) * 0.32,
                    speed: 0.3 + (i % 4) * 0.1,
                };
                rig.add(d);
                droplets.push(d);
            }

            wrap.addEventListener('pointermove', (e) => {
                const r = wrap.getBoundingClientRect();
                uMouse.value.x = ((e.clientX - r.left) / r.width - 0.5) * 1.4;
                uMouse.value.y = ((e.clientY - r.top) / r.height - 0.5) * -1.4;
            }, { passive: true });

            wrap.addEventListener('pointerdown', () => {
                uClickTime.value = uTime.value;
                uClickStrength.value = 1.0;
            });

            const onResize = () => {
                if (!wrap.clientWidth || !wrap.clientHeight) return;
                camera.aspect = wrap.clientWidth / wrap.clientHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(wrap.clientWidth, wrap.clientHeight, false);
            };
            window.addEventListener('resize', onResize);

            let lastTime = performance.now();
            let elapsed = 0;
            let raf = null;

            const tick = (now) => {
                if (document.hidden) { raf = null; return; }
                const dt = Math.min(0.05, (now - lastTime) / 1000);
                lastTime = now;
                if (!prefersReducedMotion) {
                    elapsed += dt;
                    uTime.value = elapsed;
                    rig.rotation.y = elapsed * 0.22 + uMouse.value.x * 0.35;
                    rig.rotation.x = Math.sin(elapsed * 0.42) * 0.16 + uMouse.value.y * 0.25;
                    droplets.forEach((d) => {
                        // Droplets separate outward then gradually merge back inward
                        const cycle = 0.5 + 0.5 * Math.sin(elapsed * 0.65 + d.userData.phase);
                        const radius = 0.65 + cycle * 1.25;
                        const a = d.userData.angle + elapsed * d.userData.speed;
                        d.position.set(
                            Math.cos(a) * radius,
                            d.userData.yBase + Math.sin(elapsed * 1.4 + d.userData.angle) * 0.22,
                            Math.sin(a) * (radius * 0.55)
                        );
                    });
                }
                renderer.render(scene, camera);
                raf = requestAnimationFrame(tick);
            };

            document.addEventListener('visibilitychange', () => {
                if (!document.hidden && !raf) {
                    lastTime = performance.now();
                    raf = requestAnimationFrame(tick);
                }
            });
            raf = requestAnimationFrame(tick);
        } catch (err) {}
    }

    document.addEventListener('DOMContentLoaded', function () {
        initIntroOverlay();
        initIcons();
        initGsapAnimations();
        initMagneticButtons();
        initBloodCursor();

        document.querySelectorAll('[data-blood-liquid-canvas]').forEach((c) => {
            mountBloodLiquidCanvas(c);
        });

        document.querySelectorAll('[data-theme-toggle]').forEach((btn) => {
            btn.addEventListener('click', function () {
                const current = root.getAttribute('data-theme') || 'dark';
                const next = current === 'dark' ? 'light' : 'dark';
                localStorage.setItem(THEME_KEY, next);
                applyTheme(next);
            });
        });

        const sidebar = document.getElementById('pxSidebar');
        const backdrop = document.getElementById('pxSidebarBackdrop');
        const desktopToggle = document.getElementById('pxSidebarToggle');
        const mobileToggle = document.getElementById('pxMobileMenuToggle');

        if (desktopToggle && sidebar) {
            desktopToggle.addEventListener('click', function () {
                sidebar.classList.toggle('collapsed');
            });
        }
        if (mobileToggle && sidebar && backdrop) {
            mobileToggle.addEventListener('click', function () {
                sidebar.classList.toggle('mobile-open');
                backdrop.classList.toggle('show');
            });
            backdrop.addEventListener('click', function () {
                sidebar.classList.remove('mobile-open');
                backdrop.classList.remove('show');
            });
        }

        document.querySelectorAll('.pw-toggle-btn').forEach((btn) => {
            btn.addEventListener('click', function () {
                const targetId = btn.getAttribute('data-target');
                const input = document.getElementById(targetId);
                if (!input) return;
                const icon = btn.querySelector('i');
                if (input.type === 'password') {
                    input.type = 'text';
                    if (icon) icon.className = 'bi bi-eye-slash';
                } else {
                    input.type = 'password';
                    if (icon) icon.className = 'bi bi-eye';
                }
            });
        });

        document.querySelectorAll('[data-copy-link]').forEach((btn) => {
            btn.addEventListener('click', async function () {
                const url = btn.getAttribute('data-copy-link');
                if (!url) return;
                try {
                    await navigator.clipboard.writeText(url);
                    const original = btn.innerHTML;
                    btn.innerHTML = '<i class="bi bi-check2"></i> Copied';
                    setTimeout(() => { btn.innerHTML = original; }, 1800);
                } catch (err) {
                    window.prompt('Copy link:', url);
                }
            });
        });

        document.querySelectorAll('input[type="file"][data-image-preview]').forEach((input) => {
            input.addEventListener('change', function () {
                const targetSelector = input.getAttribute('data-image-preview');
                const previewEl = document.querySelector(targetSelector);
                if (!previewEl || !input.files || !input.files[0]) return;
                const reader = new FileReader();
                reader.onload = function (ev) {
                    previewEl.src = ev.target.result;
                    previewEl.classList.remove('d-none');
                };
                reader.readAsDataURL(input.files[0]);
            });
        });
    });

    window.PXUtils = { isWebGLAvailable, prefersReducedMotion, detectDefaultQuality, QUALITY_KEY };
})();
