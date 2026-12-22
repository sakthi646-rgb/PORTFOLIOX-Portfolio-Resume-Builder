import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    createPlanetTexture,
    createNebulaTexture,
    initCinematicScroll,
    disposeThreeScene,
    startLoopWithVisibilityAndResize,
    prefersReducedMotion,
    getQualityConfig,
} from './_shared3d.js';

export async function mount(stageEl, { rootEl, qualityLevel }) {
    const quality = getQualityConfig(qualityLevel);
    const canvas = stageEl.querySelector('.pt-3d-canvas');
    const reporter = createLoadingReporter(stageEl);
    reporter.setProgress(25);

    const renderer = createRenderer(canvas, stageEl, { quality });
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x020102, 0.016);
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.75, quality);

    const UNIVERSE_CAM = [0, 3.6, 11.4];
    const camera = new THREE.PerspectiveCamera(46, stageEl.clientWidth / stageEl.clientHeight, 0.1, 160);
    camera.position.set(...UNIVERSE_CAM);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    scene.add(new THREE.AmbientLight(0x350000, 0.45));
    const sunLight = new THREE.PointLight(0xFF1525, 12.0, 55);
    sunLight.position.set(0, 0, 0);
    scene.add(sunLight);

    // Optimized Starfield (Thousands of Stars)
    const starCount = Math.round(2400 * quality.particleScale);
    const pos = new Float32Array(starCount * 3);
    const cols = new Float32Array(starCount * 3);
    const c1 = new THREE.Color('#FFFFFF');
    const c2 = new THREE.Color('#FF1525');
    for (let i = 0; i < starCount; i++) {
        const r = Math.random() * 22 + 3.0;
        const theta = Math.random() * Math.PI * 2;
        const phi = Math.acos(2 * Math.random() - 1);
        pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
        pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta) * 0.45;
        pos[i * 3 + 2] = r * Math.cos(phi);
        const col = i % 4 === 0 ? c2 : c1;
        cols[i * 3] = col.r; cols[i * 3 + 1] = col.g; cols[i * 3 + 2] = col.b;
    }
    const starGeo = new THREE.BufferGeometry();
    starGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    starGeo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    const starField = new THREE.Points(starGeo, new THREE.PointsMaterial({ size: 0.075, vertexColors: true, transparent: true, opacity: 0.85, depthWrite: false }));
    scene.add(starField);

    // Animated Nebula Clouds
    const nebulaTex = createNebulaTexture();
    const nebulae = [];
    for (let n = 0; n < 5; n++) {
        const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: nebulaTex, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false }));
        const ang = (n / 5) * Math.PI * 2;
        spr.position.set(Math.cos(ang) * 9.5, (n % 2 === 0 ? 1.5 : -1.2), Math.sin(ang) * 9.5 - 2);
        spr.scale.set(9, 9, 1);
        scene.add(spr);
        nebulae.push(spr);
    }

    // Central Star -> Introduction
    const sunMesh = new THREE.Mesh(
        new THREE.SphereGeometry(0.95, 36, 36),
        new THREE.MeshStandardMaterial({ color: 0xFF1525, emissive: 0xB80000, emissiveIntensity: 1.4, roughness: 0.25 })
    );
    sunMesh.userData = { section: 'section-intro-hero', label: 'Central Star · Introduction', orbit: 0 };
    scene.add(sunMesh);

    const corona = new THREE.Mesh(
        new THREE.SphereGeometry(1.18, 32, 32),
        new THREE.ShaderMaterial({
            transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
            vertexShader: `varying vec3 vNorm; void main(){ vNorm = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
            fragmentShader: `varying vec3 vNorm; void main(){ float i = pow(0.66 - dot(vNorm, vec3(0.0,0.0,1.0)), 2.4); gl_FragColor = vec4(1.0, 0.08, 0.14, clamp(i,0.0,1.0)*0.85); }`,
        })
    );
    sunMesh.add(corona);

    // 7 Planets Mapped to Portfolio Sections
    const planetSpecs = [
        { name: 'Mercury', section: 'section-about', label: 'Mercury · About Me', radius: 0.24, orbit: 1.85, angle: 0.4, tex: createPlanetTexture('#262222', '#780000'), ring: false },
        { name: 'Venus', section: 'section-skills', label: 'Venus · Skills', radius: 0.34, orbit: 2.75, angle: 1.3, tex: createPlanetTexture('#2e0e08', '#B80000'), ring: false },
        { name: 'Earth', section: 'section-projects', label: 'Earth · Projects', radius: 0.38, orbit: 3.75, angle: 2.2, tex: createPlanetTexture('#0d1016', '#FF1525'), ring: false },
        { name: 'Mars', section: 'section-experience', label: 'Mars · Experience', radius: 0.30, orbit: 4.75, angle: 3.1, tex: createPlanetTexture('#350505', '#B80000'), ring: false },
        { name: 'Jupiter', section: 'section-education', label: 'Jupiter · Education', radius: 0.62, orbit: 6.0, angle: 4.1, tex: createPlanetTexture('#210806', '#FF1525'), ring: false },
        { name: 'Saturn', section: 'section-certifications', label: 'Saturn · Certifications', radius: 0.50, orbit: 7.45, angle: 5.0, tex: createPlanetTexture('#190c08', '#B80000'), ring: true },
        { name: 'Neptune', section: 'section-contact', label: 'Neptune · Contact', radius: 0.40, orbit: 8.8, angle: 5.9, tex: createPlanetTexture('#09060d', '#780000'), ring: false },
    ];

    const clickableBodies = [sunMesh];
    const planetMeshes = [];

    planetSpecs.forEach((spec) => {
        const ringPath = new THREE.Mesh(
            new THREE.RingGeometry(spec.orbit - 0.014, spec.orbit + 0.014, 72),
            new THREE.MeshBasicMaterial({ color: 0x780000, side: THREE.DoubleSide, transparent: true, opacity: 0.42 })
        );
        ringPath.rotation.x = Math.PI / 2;
        scene.add(ringPath);

        const mesh = new THREE.Mesh(
            new THREE.SphereGeometry(spec.radius, 32, 32),
            new THREE.MeshStandardMaterial({ map: spec.tex, roughness: 0.42, metalness: 0.22 })
        );
        mesh.position.set(Math.cos(spec.angle) * spec.orbit, 0, Math.sin(spec.angle) * spec.orbit);
        mesh.userData = { ...spec };

        const atmo = new THREE.Mesh(
            new THREE.SphereGeometry(spec.radius * 1.15, 24, 24),
            new THREE.MeshBasicMaterial({ color: 0xFF1525, transparent: true, opacity: 0.14, side: THREE.BackSide })
        );
        mesh.add(atmo);

        if (spec.ring) {
            const pRing = new THREE.Mesh(
                new THREE.RingGeometry(spec.radius * 1.38, spec.radius * 2.25, 56),
                new THREE.MeshBasicMaterial({ color: 0xFF1525, side: THREE.DoubleSide, transparent: true, opacity: 0.52 })
            );
            pRing.rotation.x = Math.PI / 2.3;
            mesh.add(pRing);
        }

        scene.add(mesh);
        planetMeshes.push(mesh);
        clickableBodies.push(mesh);
    });

    // Asteroid Belt between Mars & Jupiter
    const asteroids = [];
    const astCount = Math.round(48 * quality.particleScale);
    const astGeo = new THREE.DodecahedronGeometry(0.08, 0);
    const astMat = new THREE.MeshStandardMaterial({ color: 0x1a1818, metalness: 0.65, roughness: 0.55 });
    for (let i = 0; i < astCount; i++) {
        const a = new THREE.Mesh(astGeo, astMat);
        const ang = (i / astCount) * Math.PI * 2;
        const r = 5.25 + (i % 5) * 0.16;
        a.position.set(Math.cos(ang) * r, ((i % 3) - 1) * 0.25, Math.sin(ang) * r);
        a.userData = { ang, r };
        scene.add(a);
        asteroids.push(a);
    }

    const statusEl = rootEl.querySelector('[data-cosmic-status]');
    let zoomedTarget = null;

    const zoomToTarget = (sectionId, label) => {
        const body = clickableBodies.find((b) => b.userData.section === sectionId);
        if (body) {
            zoomedTarget = body;
            if (statusEl) statusEl.textContent = label || body.userData.label;
            if (window.gsap) {
                window.gsap.to(camera.position, {
                    x: body.position.x + (body.userData.radius || 0.9) * 1.8,
                    y: (body.userData.radius || 0.9) * 1.4 + 0.55,
                    z: body.position.z + (body.userData.radius || 0.9) * 3.2 + 1.2,
                    duration: 1.0,
                    ease: 'power3.out',
                });
                window.gsap.to(controls.target, {
                    x: body.position.x,
                    y: body.position.y,
                    z: body.position.z,
                    duration: 1.0,
                    ease: 'power3.out',
                });
            }
        }
        const target = rootEl.querySelector(`#${sectionId}`) || rootEl.querySelector('.pt-hero');
        if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const returnToUniverse = () => {
        zoomedTarget = null;
        if (statusEl) statusEl.textContent = 'Universe Overview · Click any Planet to Zoom';
        if (window.gsap) {
            window.gsap.to(camera.position, { x: UNIVERSE_CAM[0], y: UNIVERSE_CAM[1], z: UNIVERSE_CAM[2], duration: 1.0, ease: 'power3.out' });
            window.gsap.to(controls.target, { x: 0, y: 0, z: 0, duration: 1.0, ease: 'power3.out' });
        }
    };

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onCanvasClick = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(clickableBodies, false);
        if (hits.length) zoomToTarget(hits[0].object.userData.section, hits[0].object.userData.label);
    };
    canvas.addEventListener('click', onCanvasClick);

    rootEl.querySelectorAll('[data-cosmic-sector]').forEach((btn) => {
        btn.addEventListener('click', () => zoomToTarget(btn.getAttribute('data-cosmic-sector'), btn.textContent.trim()));
    });
    rootEl.querySelectorAll('[data-cosmic-return]').forEach((btn) => {
        btn.addEventListener('click', returnToUniverse);
    });

    const cleanupScroll = initCinematicScroll(rootEl, camera, UNIVERSE_CAM[2], returnToUniverse);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            starField.rotation.y = elapsed * 0.015;
            sunMesh.rotation.y = elapsed * 0.14;
            nebulae.forEach((n, idx) => { n.material.rotation = elapsed * 0.04 * (idx % 2 ? 1 : -1); });
            planetMeshes.forEach((m, idx) => {
                if (zoomedTarget !== m) {
                    const ang = m.userData.angle + elapsed * (0.14 / (idx + 1));
                    m.position.x = Math.cos(ang) * m.userData.orbit;
                    m.position.z = Math.sin(ang) * m.userData.orbit;
                }
                m.rotation.y = elapsed * 0.4;
            });
            asteroids.forEach((a, idx) => {
                const ang = a.userData.ang + elapsed * 0.09;
                a.position.x = Math.cos(ang) * a.userData.r;
                a.position.z = Math.sin(ang) * a.userData.r;
                a.rotation.x = elapsed + idx;
            });
        }
        controls.update();
        pipeline.render();
    });

    return () => {
        stopLoop();
        cleanupScroll();
        canvas.removeEventListener('click', onCanvasClick);
        disposeThreeScene({ renderer, scene, controls, pipeline, extraDisposables: [disposeEnv] });
    };
}
