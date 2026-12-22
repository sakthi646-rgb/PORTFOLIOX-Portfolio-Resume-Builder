import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    loadGlbAsset,
    createMarbleTextures,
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
    reporter.setProgress(20);

    const renderer = createRenderer(canvas, stageEl, { shadows: true, quality });
    const scene = new THREE.Scene();
    const disposeEnv = applyRoomEnvironment(renderer, scene, 1.15, quality);

    const camera = new THREE.PerspectiveCamera(40, stageEl.clientWidth / stageEl.clientHeight, 0.1, 50);
    camera.position.set(0, 0.45, 4.4);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    const rimLight = new THREE.PointLight(0xFFFFFF, 4.8, 18);
    rimLight.position.set(2.8, 2.5, 3.0);
    rimLight.castShadow = quality.shadows;
    scene.add(rimLight);
    const crimsonVelvetLight = new THREE.PointLight(0xB80000, 7.5, 18);
    crimsonVelvetLight.position.set(-2.5, -1.2, 2.5);
    scene.add(crimsonVelvetLight);

    // Veined Black Marble Floor
    const marble = createMarbleTextures();
    const marbleFloor = new THREE.Mesh(
        new THREE.PlaneGeometry(14, 14),
        new THREE.MeshStandardMaterial({ map: marble.map, roughnessMap: marble.rough, metalness: 0.85, roughness: 0.18 })
    );
    marbleFloor.rotation.x = -Math.PI / 2;
    marbleFloor.position.y = -1.45;
    marbleFloor.receiveShadow = quality.shadows;
    scene.add(marbleFloor);
    addContactShadow(scene, 1.6, -1.43);

    const royalGroup = new THREE.Group();
    scene.add(royalGroup);

    try {
        const gltf = await loadGlbAsset(`${staticUrl}models/royal_monolith.glb`, reporter, 25, 88);
        gltf.scene.traverse((o) => { if (o.isMesh) o.castShadow = quality.shadows; });
        royalGroup.add(gltf.scene);
    } catch (e) {}

    if (window.gsap && !prefersReducedMotion()) {
        window.gsap.from(rootEl.querySelectorAll('.pt-card'), {
            y: 18, opacity: 0, duration: 0.65, stagger: 0.05, ease: 'power2.out', clearProps: 'transform,opacity',
        });
    }

    const cleanupScroll = initCinematicScroll(rootEl, camera, 4.4);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            royalGroup.rotation.y = elapsed * 0.22;
            royalGroup.position.y = Math.sin(elapsed * 0.9) * 0.07;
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
