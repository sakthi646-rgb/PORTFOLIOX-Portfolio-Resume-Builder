import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    createWoodTextures,
    createCityWindowTexture,
    createTextBadgeTexture,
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
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.55, quality);

    const camera = new THREE.PerspectiveCamera(45, stageEl.clientWidth / stageEl.clientHeight, 0.1, 60);
    camera.position.set(3.2, 2.3, 4.6);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;
    controls.target.set(0, 0.85, -0.2);

    scene.add(new THREE.AmbientLight(0x450508, 0.55));
    const dirLight = new THREE.DirectionalLight(0xFF1525, 2.2);
    dirLight.position.set(4, 6, 4);
    dirLight.castShadow = quality.shadows;
    if (quality.shadows) dirLight.shadow.mapSize.set(quality.shadowSize, quality.shadowSize);
    scene.add(dirLight);

    const deskLamp = new THREE.SpotLight(0xFF1525, 8.5, 14, 0.72, 0.5);
    deskLamp.position.set(-1.3, 2.5, 0.5);
    deskLamp.castShadow = quality.shadows;
    scene.add(deskLamp);

    // Floor & Back Wall
    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(11, 9),
        new THREE.MeshStandardMaterial({ color: 0x050505, roughness: 0.35, metalness: 0.45 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = quality.shadows;
    scene.add(floor);

    const wall = new THREE.Mesh(
        new THREE.PlaneGeometry(11, 5.5),
        new THREE.MeshStandardMaterial({ color: 0x0b0b0b, roughness: 0.88 })
    );
    wall.position.set(0, 2.75, -1.7);
    wall.receiveShadow = quality.shadows;
    scene.add(wall);

    // Nighttime City View Window
    const windowFrame = new THREE.Mesh(
        new THREE.BoxGeometry(2.1, 1.5, 0.08),
        new THREE.MeshStandardMaterial({ color: 0x161616, metalness: 0.8, roughness: 0.25 })
    );
    windowFrame.position.set(-2.3, 2.35, -1.66);
    scene.add(windowFrame);
    const cityGlass = new THREE.Mesh(
        new THREE.PlaneGeometry(1.9, 1.32),
        new THREE.MeshBasicMaterial({ map: createCityWindowTexture() })
    );
    cityGlass.position.set(-2.3, 2.35, -1.61);
    scene.add(cityGlass);

    // Wooden Desk + RGB Crimson Strip
    const wood = createWoodTextures();
    const deskTop = new THREE.Mesh(
        new THREE.BoxGeometry(3.6, 0.1, 1.5),
        new THREE.MeshStandardMaterial({ map: wood.map, bumpMap: wood.bump, bumpScale: 0.015, roughness: 0.45, metalness: 0.15 })
    );
    deskTop.position.set(0, 0.88, -0.35);
    deskTop.castShadow = quality.shadows;
    deskTop.receiveShadow = quality.shadows;
    scene.add(deskTop);

    const rgbStrip = new THREE.Mesh(
        new THREE.BoxGeometry(3.62, 0.025, 0.03),
        new THREE.MeshBasicMaterial({ color: 0xFF1525 })
    );
    rgbStrip.position.set(0, 0.88, 0.41);
    scene.add(rgbStrip);

    // Mechanical Keyboard
    const kb = new THREE.Mesh(
        new THREE.BoxGeometry(0.95, 0.04, 0.34),
        new THREE.MeshStandardMaterial({ color: 0x111111, emissive: 0x350000, metalness: 0.7, roughness: 0.25 })
    );
    kb.position.set(0, 0.95, 0.05);
    scene.add(kb);

    // Coffee Cup
    const cup = new THREE.Mesh(
        new THREE.CylinderGeometry(0.08, 0.065, 0.16, 16),
        new THREE.MeshStandardMaterial({ color: 0xB80000, roughness: 0.25, metalness: 0.3 })
    );
    cup.position.set(-1.35, 1.01, 0.1);
    cup.castShadow = quality.shadows;
    scene.add(cup);

    // 1. Gaming Laptop -> Projects
    const laptopGroup = new THREE.Group();
    laptopGroup.position.set(-0.65, 0.95, -0.35);
    const lapBase = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.035, 0.56), new THREE.MeshStandardMaterial({ color: 0x171717, metalness: 0.85, roughness: 0.2 }));
    const lapScreen = new THREE.Mesh(
        new THREE.BoxGeometry(0.85, 0.52, 0.025),
        new THREE.MeshStandardMaterial({ map: createTextBadgeTexture('PROJECTS // LAB', '#FF1525', '#060606'), emissive: 0x350000 })
    );
    lapScreen.position.set(0, 0.27, -0.26);
    lapScreen.rotation.x = -0.18;
    laptopGroup.add(lapBase, lapScreen);
    laptopGroup.traverse((o) => { if (o.isMesh) o.userData = { targetSection: 'section-projects', focusPos: [-0.4, 1.65, 1.9], label: 'Laptop -> Projects' }; });
    scene.add(laptopGroup);

    // 2. Multiple Monitors -> Skills
    const monitorsGroup = new THREE.Group();
    monitorsGroup.position.set(0.55, 1.42, -0.78);
    [-0.55, 0.55].forEach((mx, i) => {
        const mon = new THREE.Mesh(
            new THREE.BoxGeometry(0.95, 0.58, 0.04),
            new THREE.MeshStandardMaterial({ map: createTextBadgeTexture(i === 0 ? 'SKILLS // STACK' : 'CODE // TELEMETRY', '#FF1525', '#050505'), emissive: 0x350000 })
        );
        mon.position.x = mx;
        mon.rotation.y = i === 0 ? 0.14 : -0.14;
        monitorsGroup.add(mon);
    });
    monitorsGroup.traverse((o) => { if (o.isMesh) o.userData = { targetSection: 'section-skills', focusPos: [0.6, 1.85, 1.7], label: 'Monitors -> Skills' }; });
    scene.add(monitorsGroup);

    // 3. Bookshelf -> Education
    const shelfGroup = new THREE.Group();
    shelfGroup.position.set(-2.6, 1.1, -1.0);
    const shelf = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.1, 0.46), new THREE.MeshStandardMaterial({ color: 0x0f0f0f, roughness: 0.6 }));
    shelfGroup.add(shelf);
    [0xFF1525, 0xB80000, 0x780000, 0x350000, 0x292929].forEach((col, i) => {
        const b = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.4, 0.34), new THREE.MeshStandardMaterial({ color: col, roughness: 0.35 }));
        b.position.set(-0.34 + i * 0.17, 0.55, 0.08);
        shelfGroup.add(b);
    });
    shelfGroup.traverse((o) => { if (o.isMesh) o.userData = { targetSection: 'section-education', focusPos: [-1.4, 1.75, 1.8], label: 'Bookshelf -> Education' }; });
    scene.add(shelfGroup);

    // 4. Certificates -> Achievements
    const certGroup = new THREE.Group();
    certGroup.position.set(1.2, 2.25, -1.64);
    [0, 0.96].forEach((cx, i) => {
        const f = new THREE.Mesh(
            new THREE.BoxGeometry(0.78, 0.54, 0.04),
            new THREE.MeshStandardMaterial({ map: createTextBadgeTexture(i === 0 ? 'ACHIEVEMENTS' : 'CERTIFICATES', '#FF1525', '#090909') })
        );
        f.position.x = cx;
        certGroup.add(f);
    });
    certGroup.traverse((o) => { if (o.isMesh) o.userData = { targetSection: 'section-achievements', focusPos: [1.5, 2.1, 1.7], label: 'Certificates -> Achievements' }; });
    scene.add(certGroup);

    // 5. Smartphone -> Contact
    const phone = new THREE.Mesh(
        new THREE.BoxGeometry(0.2, 0.02, 0.38),
        new THREE.MeshStandardMaterial({ color: 0x161616, emissive: 0x780000, map: createTextBadgeTexture('CONTACT', '#FF1525', '#050505') })
    );
    phone.position.set(1.2, 0.95, 0.1);
    phone.userData = { targetSection: 'section-contact', focusPos: [1.3, 1.65, 1.8], label: 'Phone -> Contact' };
    scene.add(phone);

    // 6. Desk Photograph -> About me
    const photo = new THREE.Mesh(
        new THREE.BoxGeometry(0.36, 0.44, 0.04),
        new THREE.MeshStandardMaterial({ map: createTextBadgeTexture('ABOUT ME', '#FF1525', '#100304') })
    );
    photo.position.set(-1.35, 1.15, -0.55);
    photo.rotation.y = 0.35;
    photo.userData = { targetSection: 'section-about', focusPos: [-1.1, 1.65, 1.7], label: 'Desk Photo -> About Me' };
    scene.add(photo);

    const statusBadge = rootEl.querySelector('[data-workspace-status]');
    const focusObject = (targetSection, focusPos, label) => {
        if (statusBadge && label) statusBadge.textContent = label;
        if (window.gsap && focusPos) {
            window.gsap.to(camera.position, { x: focusPos[0], y: focusPos[1], z: focusPos[2], duration: 0.85, ease: 'power2.out' });
        }
        if (targetSection) {
            const sec = rootEl.querySelector(`#${targetSection}`);
            if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    };

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const interactives = [laptopGroup, monitorsGroup, shelfGroup, certGroup, phone, photo];
    const onCanvasClick = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(interactives, true);
        if (hits.length && hits[0].object.userData.targetSection) {
            const { targetSection, focusPos, label } = hits[0].object.userData;
            focusObject(targetSection, focusPos, label);
        }
    };
    canvas.addEventListener('click', onCanvasClick);

    rootEl.querySelectorAll('[data-workspace-focus]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const mode = btn.getAttribute('data-workspace-focus');
            if (mode === 'projects') focusObject('section-projects', [-0.4, 1.65, 1.9], 'Laptop -> Projects');
            else if (mode === 'skills') focusObject('section-skills', [0.6, 1.85, 1.7], 'Monitors -> Skills');
            else if (mode === 'education') focusObject('section-education', [-1.4, 1.75, 1.8], 'Bookshelf -> Education');
            else if (mode === 'achievements') focusObject('section-achievements', [1.5, 2.1, 1.7], 'Certificates -> Achievements');
            else if (mode === 'contact') focusObject('section-contact', [1.3, 1.65, 1.8], 'Phone -> Contact');
            else if (mode === 'about') focusObject('section-about', [-1.1, 1.65, 1.7], 'Desk Photo -> About Me');
            else focusObject(null, [3.2, 2.3, 4.6], 'Click Laptop, Monitors, Bookshelf, Certificates, Phone, or Photo');
        });
    });

    const cleanupScroll = initCinematicScroll(rootEl, camera, 4.6);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            deskLamp.intensity = 8.2 + Math.sin(elapsed * 2.2) * 0.45;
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
