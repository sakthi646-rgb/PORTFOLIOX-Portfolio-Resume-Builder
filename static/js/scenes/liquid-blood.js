import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    createNoiseBumpMap,
    addContactShadow,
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

    const renderer = createRenderer(canvas, stageEl, { shadows: true, quality });
    const scene = new THREE.Scene();
    const disposeEnv = applyRoomEnvironment(renderer, scene, 1.25, quality);

    const camera = new THREE.PerspectiveCamera(42, stageEl.clientWidth / stageEl.clientHeight, 0.1, 50);
    camera.position.set(0, 0.55, 4.3);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    const key = new THREE.PointLight(0xFF1525, 9.0, 18);
    key.position.set(2.5, 2.5, 3.2);
    key.castShadow = quality.shadows;
    scene.add(key);
    const spec = new THREE.PointLight(0xFFFFFF, 4.5, 16);
    spec.position.set(-2.5, 2.0, 2.5);
    scene.add(spec);
    const deep = new THREE.PointLight(0x350000, 6.0, 16);
    deep.position.set(0, -2.0, 1.5);
    scene.add(deep);

    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(14, 14),
        new THREE.MeshStandardMaterial({ color: 0x040404, metalness: 0.94, roughness: 0.08 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -1.45;
    floor.receiveShadow = quality.shadows;
    scene.add(floor);
    addContactShadow(scene, 1.6, -1.43);

    const uTime = { value: 0 };
    const uMouse = { value: new THREE.Vector2(0, 0) };
    const uScrollMorph = { value: 0 };
    const uClickTime = { value: -10 };

    const sphereGeo = new THREE.IcosahedronGeometry(1.12, quality.level === 'LOW' ? 3 : 5);
    const bloodMat = new THREE.MeshPhysicalMaterial({
        color: 0x780000,
        emissive: 0x260000,
        metalness: 0.16,
        roughness: 0.05,
        bumpMap: createNoiseBumpMap(128, 12),
        bumpScale: 0.004,
        clearcoat: 1.0,
        clearcoatRoughness: 0.03,
        transmission: quality.level === 'LOW' ? 0 : 0.30,
        thickness: 1.8,
        ior: 1.42,
        reflectivity: 1.0,
    });

    bloodMat.onBeforeCompile = (shader) => {
        shader.uniforms.uTime = uTime;
        shader.uniforms.uMouse = uMouse;
        shader.uniforms.uScrollMorph = uScrollMorph;
        shader.uniforms.uClickTime = uClickTime;
        shader.vertexShader = `
            uniform float uTime;
            uniform vec2 uMouse;
            uniform float uScrollMorph;
            uniform float uClickTime;
        ` + shader.vertexShader;
        shader.vertexShader = shader.vertexShader.replace(
            '#include <begin_vertex>',
            `
            #include <begin_vertex>
            float freq = 3.0 + uScrollMorph * 3.5;
            float amp = 0.16 + uScrollMorph * 0.12;
            float ripple = sin(position.x * freq + uTime * 1.7 + uMouse.x * 2.2)
                         * cos(position.y * freq - uTime * 1.4 + uMouse.y * 2.2)
                         * sin(position.z * 2.8 + uTime * 1.2);
            float age = max(0.0, uTime - uClickTime);
            float shock = sin(length(position) * 8.0 - age * 12.0) * exp(-age * 2.5) * 0.22;
            transformed += normal * (ripple * amp + shock);
            transformed.y *= (1.0 + sin(uScrollMorph * 3.14159) * 0.22);
            `
        );
    };

    const liquidSphere = new THREE.Mesh(sphereGeo, bloodMat);
    liquidSphere.castShadow = quality.shadows;
    scene.add(liquidSphere);

    const dropCount = Math.round(14 * quality.particleScale);
    const droplets = [];
    const dropGeo = new THREE.SphereGeometry(0.11, 20, 20);
    for (let i = 0; i < dropCount; i++) {
        const d = new THREE.Mesh(dropGeo, bloodMat);
        d.scale.setScalar(0.45 + (i % 4) * 0.24);
        d.userData = { angle: (i / dropCount) * Math.PI * 2, r: 1.55 + (i % 3) * 0.3, y: ((i % 5) - 2) * 0.3 };
        scene.add(d);
        droplets.push(d);
    }

    const onMove = (e) => {
        const r = stageEl.getBoundingClientRect();
        uMouse.value.x = (e.clientX - r.left) / r.width - 0.5;
        uMouse.value.y = (e.clientY - r.top) / r.height - 0.5;
    };
    const onDown = () => { uClickTime.value = uTime.value; };
    stageEl.addEventListener('pointermove', onMove, { passive: true });
    stageEl.addEventListener('pointerdown', onDown);

    const onScroll = () => {
        const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        uScrollMorph.value = Math.min(1, Math.max(0, window.scrollY / maxScroll));
    };
    window.addEventListener('scroll', onScroll, { passive: true });

    rootEl.querySelectorAll('[data-liquid-section]').forEach((btn, idx) => {
        btn.addEventListener('click', () => {
            if (window.gsap) window.gsap.to(uScrollMorph, { value: (idx + 1) / 5, duration: 0.7, ease: 'power2.out' });
        });
    });

    const cleanupScroll = initCinematicScroll(rootEl, camera, 4.3);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            uTime.value = elapsed;
            liquidSphere.rotation.y = elapsed * 0.24 + uScrollMorph.value * 1.6;
            liquidSphere.position.y = Math.sin(elapsed * 1.2) * 0.08;
            droplets.forEach((d, idx) => {
                const a = d.userData.angle + elapsed * (0.32 + (idx % 3) * 0.1);
                const r = d.userData.r + uScrollMorph.value * 0.45;
                d.position.set(
                    Math.cos(a) * r + uMouse.value.x * 0.35,
                    d.userData.y + Math.sin(elapsed * 1.4 + a) * 0.2,
                    Math.sin(a) * r + uMouse.value.y * 0.35
                );
            });
        }
        controls.update();
        pipeline.render();
    });

    return () => {
        stopLoop();
        cleanupScroll();
        stageEl.removeEventListener('pointermove', onMove);
        stageEl.removeEventListener('pointerdown', onDown);
        window.removeEventListener('scroll', onScroll);
        disposeThreeScene({ renderer, scene, controls, pipeline, extraDisposables: [disposeEnv] });
    };
}
