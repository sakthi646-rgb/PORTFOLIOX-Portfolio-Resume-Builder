import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    loadGlbAsset,
    createTextBadgeTexture,
    createMathHologramTexture,
    addContactShadow,
    initCinematicScroll,
    disposeThreeScene,
    startLoopWithVisibilityAndResize,
    prefersReducedMotion,
    getQualityConfig,
} from './_shared3d.js';

export async function mount(stageEl, { staticUrl, rootEl, qualityLevel }) {
    const quality = getQualityConfig(qualityLevel);
    const canvas = stageEl.querySelector('.pt-3d-canvas');
    const reporter = createLoadingReporter(stageEl);
    reporter.setProgress(15);

    const renderer = createRenderer(canvas, stageEl, { shadows: true, quality });
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x040102, 0.06);
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.9, quality);

    const camera = new THREE.PerspectiveCamera(42, stageEl.clientWidth / stageEl.clientHeight, 0.1, 60);
    camera.position.set(0, 0.45, 4.75);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    const crimsonKey = new THREE.PointLight(0xFF1525, 8.5, 16);
    crimsonKey.position.set(2.4, 2.0, 3.0);
    scene.add(crimsonKey);
    const rim = new THREE.PointLight(0xFFFFFF, 3.6, 14);
    rim.position.set(-2.6, 2.2, -1.5);
    scene.add(rim);

    const headGroup = new THREE.Group();
    scene.add(headGroup);
    addContactShadow(scene, 1.8, -1.25);

    try {
        const gltf = await loadGlbAsset(`${staticUrl}models/neural_head.glb`, reporter, 20, 80);
        headGroup.add(gltf.scene);
    } catch (e) {}

    // Transparent Neural Connections & Animated Red Electrical Signals (GLSL Pulse)
    const nodePositions = [];
    const nodeCount = Math.round(30 * quality.particleScale);
    const nodeGeo = new THREE.SphereGeometry(0.04, 10, 10);
    const nodeMat = new THREE.MeshBasicMaterial({ color: 0xFF1525 });
    for (let i = 0; i < nodeCount; i++) {
        const theta = Math.random() * Math.PI * 2;
        const phi = Math.acos(2 * Math.random() - 1);
        const r = 1.45 + Math.random() * 0.55;
        const pos = new THREE.Vector3(
            r * Math.sin(phi) * Math.cos(theta),
            r * Math.sin(phi) * Math.sin(theta) * 0.85 + 0.1,
            r * Math.cos(phi)
        );
        const m = new THREE.Mesh(nodeGeo, nodeMat);
        m.position.copy(pos);
        headGroup.add(m);
        nodePositions.push(pos);
    }

    const linePts = [];
    const edges = [];
    for (let i = 0; i < nodePositions.length; i++) {
        for (let j = i + 1; j < nodePositions.length; j++) {
            if (nodePositions[i].distanceTo(nodePositions[j]) < 1.35) {
                linePts.push(nodePositions[i], nodePositions[j]);
                edges.push([nodePositions[i], nodePositions[j]]);
            }
        }
    }
    const synMat = new THREE.LineBasicMaterial({ color: 0x780000, transparent: true, opacity: 0.42 });
    headGroup.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(linePts), synMat));

    // Animated Traveling Electrical Pulses along neural paths
    const pulseCount = Math.min(18, edges.length);
    const pulses = [];
    const pulseGeo = new THREE.SphereGeometry(0.048, 10, 10);
    const pulseMat = new THREE.MeshBasicMaterial({ color: 0xFF1525 });
    for (let p = 0; p < pulseCount; p++) {
        const m = new THREE.Mesh(pulseGeo, pulseMat);
        m.userData = { edge: edges[p], offset: Math.random() };
        headGroup.add(m);
        pulses.push(m);
    }

    // Floating Mathematical Visualizations
    const mathTexA = createMathHologramTexture('∇L(θ) = -∑ y·log(ŷ)', 'OPTIMIZATION');
    const mathTexB = createMathHologramTexture('Attention(Q,K,V)', 'TRANSFORMER');
    [
        { tex: mathTexA, pos: [-2.45, 0.9, -0.6], rotY: 0.35 },
        { tex: mathTexB, pos: [2.45, -0.85, -0.6], rotY: -0.35 },
    ].forEach((m) => {
        const plane = new THREE.Mesh(
            new THREE.PlaneGeometry(1.35, 0.68),
            new THREE.MeshBasicMaterial({ map: m.tex, transparent: true, opacity: 0.85, side: THREE.DoubleSide })
        );
        plane.position.set(...m.pos);
        plane.rotation.y = m.rotY;
        headGroup.add(plane);
    });

    // 6 Interactive Brain Region Nodes Mapped to Portfolio Sections
    const interactiveDefs = [
        { section: 'section-skills', label: 'SKILLS CORTEX', pos: [-1.75, 0.85, 0.55] },
        { section: 'section-projects', label: 'ML PROJECTS', pos: [1.75, 0.85, 0.55] },
        { section: 'section-experience', label: 'EXPERIENCE HUB', pos: [-1.9, 0.05, 0.45] },
        { section: 'section-education', label: 'EDUCATION CORE', pos: [1.9, 0.05, 0.45] },
        { section: 'section-achievements', label: 'ACHIEVEMENTS', pos: [-1.65, -0.7, 0.6] },
        { section: 'section-contact', label: 'CONTACT SIGNAL', pos: [1.65, -0.7, 0.6] },
    ];
    const interactiveNodes = [];
    interactiveDefs.forEach((def) => {
        const orb = new THREE.Mesh(
            new THREE.SphereGeometry(0.14, 18, 18),
            new THREE.MeshStandardMaterial({ color: 0xFF1525, emissive: 0xB80000, emissiveIntensity: 0.95 })
        );
        orb.position.set(...def.pos);
        orb.userData = { ...def };

        const holo = new THREE.Mesh(
            new THREE.PlaneGeometry(1.12, 0.34),
            new THREE.MeshBasicMaterial({ map: createTextBadgeTexture(def.label, '#FF1525', '#080203'), transparent: true, side: THREE.DoubleSide })
        );
        holo.position.set(0, 0.28, 0);
        holo.userData = { ...def };
        orb.add(holo);

        headGroup.add(orb);
        interactiveNodes.push(orb);
    });

    const statusEl = rootEl.querySelector('[data-neural-status]');
    const focusNode = (sectionId, label) => {
        if (statusEl && label) statusEl.textContent = `Signal Active -> ${label}`;
        const sec = rootEl.querySelector(`#${sectionId}`);
        if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onCanvasClick = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(interactiveNodes, true);
        if (hits.length && hits[0].object.userData.section) {
            focusNode(hits[0].object.userData.section, hits[0].object.userData.label);
        }
    };
    canvas.addEventListener('click', onCanvasClick);

    rootEl.querySelectorAll('[data-neural-node]').forEach((btn) => {
        btn.addEventListener('click', () => focusNode(btn.getAttribute('data-neural-node'), btn.textContent.trim()));
    });

    const cleanupScroll = initCinematicScroll(rootEl, camera, 4.75);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            headGroup.rotation.y = Math.sin(elapsed * 0.35) * 0.32;
            synMat.opacity = 0.32 + Math.abs(Math.sin(elapsed * 2.0)) * 0.45;
            pulses.forEach((p) => {
                const t = (elapsed * 0.65 + p.userData.offset) % 1;
                p.position.lerpVectors(p.userData.edge[0], p.userData.edge[1], t);
            });
            interactiveNodes.forEach((n) => { n.children[0].lookAt(camera.position); });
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
