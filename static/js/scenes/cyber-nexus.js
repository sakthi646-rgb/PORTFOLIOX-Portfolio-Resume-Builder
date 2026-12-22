import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    loadGlbAsset,
    createCircuitTexture,
    createTextBadgeTexture,
    createProjectArtTexture,
    addContactShadow,
    initCinematicScroll,
    disposeThreeScene,
    startLoopWithVisibilityAndResize,
    prefersReducedMotion,
    getQualityConfig,
} from './_shared3d.js';

export async function mount(stageEl, { staticUrl, rootEl, data, qualityLevel }) {
    const quality = getQualityConfig(qualityLevel);
    const canvas = stageEl.querySelector('.pt-3d-canvas');
    const reporter = createLoadingReporter(stageEl);
    reporter.setProgress(15);

    const renderer = createRenderer(canvas, stageEl, { shadows: true, quality });
    const scene = new THREE.Scene();
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.75, quality);

    const camera = new THREE.PerspectiveCamera(44, stageEl.clientWidth / stageEl.clientHeight, 0.1, 60);
    camera.position.set(2.1, 1.5, 4.5);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    scene.add(new THREE.AmbientLight(0x350000, 0.55));
    const redKey = new THREE.PointLight(0xFF1525, 8.5, 18);
    redKey.position.set(-2.2, 2.2, 2.6);
    scene.add(redKey);
    const rim = new THREE.PointLight(0xB80000, 5.5, 16);
    rim.position.set(2.5, 1.8, -1.5);
    scene.add(rim);

    // Animated Circuit Board Floor
    const circuitTex = createCircuitTexture();
    const circuitFloor = new THREE.Mesh(
        new THREE.PlaneGeometry(12, 12),
        new THREE.MeshStandardMaterial({ map: circuitTex, emissive: 0x350000, roughness: 0.4, metalness: 0.65 })
    );
    circuitFloor.rotation.x = -Math.PI / 2;
    circuitFloor.position.y = -0.9;
    scene.add(circuitFloor);

    const rig = new THREE.Group();
    scene.add(rig);
    addContactShadow(scene, 1.8, -0.88);

    try {
        const gltf = await loadGlbAsset(`${staticUrl}models/cyber_workstation.glb`, reporter, 20, 80);
        rig.add(gltf.scene);
    } catch (e) {}

    // Floating Programming Language Symbols + Project Holograms
    const stack = (data.skills && data.skills.length ? data.skills : ['Python', 'Java', 'React.js', 'SQL', 'Django', 'ML']).slice(0, 6);
    const badges = [];
    stack.forEach((name, i) => {
        const tex = createTextBadgeTexture(name, '#FF1525', '#060203');
        const card = new THREE.Mesh(
            new THREE.PlaneGeometry(0.95, 0.36),
            new THREE.MeshBasicMaterial({ map: tex, transparent: true, side: THREE.DoubleSide })
        );
        card.userData = { angle: (i / stack.length) * Math.PI * 2, r: 2.1, y: 0.25 + (i % 3) * 0.34 };
        rig.add(card);
        badges.push(card);
    });

    const projects = (data.projects || []).slice(0, 2);
    const holoCards = [];
    projects.forEach((proj, idx) => {
        const tex = createProjectArtTexture(proj.title, proj.techs || [], '#FF1525', '#350000');
        const holo = new THREE.Mesh(
            new THREE.PlaneGeometry(1.1, 0.72),
            new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.88, side: THREE.DoubleSide })
        );
        holo.position.set(idx === 0 ? -1.9 : 1.9, 0.45, -0.4);
        holo.rotation.y = idx === 0 ? 0.35 : -0.35;
        holo.userData = { section: 'section-projects' };
        rig.add(holo);
        holoCards.push(holo);
    });

    // Interactive Terminal Typing Intro
    const termEl = rootEl.querySelector('.pt-blood-terminal-typed');
    if (termEl) {
        const fullText = termEl.getAttribute('data-terminal-text') || '> cyber_nexus.boot()';
        if (prefersReducedMotion()) {
            termEl.textContent = fullText;
        } else {
            let idx = 0;
            termEl.textContent = '';
            const timer = setInterval(() => {
                idx += 1;
                termEl.textContent = fullText.slice(0, idx);
                if (idx >= fullText.length) clearInterval(timer);
            }, 24);
        }
    }

    const cleanupScroll = initCinematicScroll(rootEl, camera, 4.5);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            circuitTex.offset.y = elapsed * 0.08;
            rig.rotation.y = Math.sin(elapsed * 0.25) * 0.18;
            badges.forEach((b) => {
                const a = b.userData.angle + elapsed * 0.32;
                b.position.set(Math.cos(a) * b.userData.r, b.userData.y + Math.sin(elapsed * 1.4 + a) * 0.1, Math.sin(a) * b.userData.r);
                b.lookAt(camera.position);
            });
            holoCards.forEach((h, i) => {
                h.position.y = 0.45 + Math.sin(elapsed * 1.3 + i) * 0.1;
            });
        }
        controls.update();
        pipeline.render();
    });

    return () => {
        stopLoop();
        cleanupScroll();
        disposeThreeScene({ renderer, scene, controls, pipeline, extraDisposables: [disposeEnv] });
    };
}
