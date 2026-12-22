import {
    THREE,
    OrbitControls,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    loadGlbAsset,
    createNoiseBumpMap,
    createNameParticleCloud,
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
    scene.fog = new THREE.FogExp2(0x060102, 0.065);
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.65, quality);

    const camera = new THREE.PerspectiveCamera(42, stageEl.clientWidth / stageEl.clientHeight, 0.1, 60);
    camera.position.set(0, 2.75, 5.2);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.enableZoom = false;

    scene.add(new THREE.AmbientLight(0x350000, 0.55));
    const crimson = new THREE.PointLight(0xFF1525, 9.0, 18);
    crimson.position.set(0, 2.0, 1.4);
    crimson.castShadow = quality.shadows;
    scene.add(crimson);
    const rim = new THREE.PointLight(0xB80000, 5.5, 16);
    rim.position.set(-2.5, 2.2, 2.2);
    scene.add(rim);

    // Ancient Stone Architecture: Carved Sanctuary Pedestal + 4 Stone Pillars
    const stoneBump = createNoiseBumpMap(128, 55);
    const stoneMat = new THREE.MeshStandardMaterial({ color: 0x161414, bumpMap: stoneBump, bumpScale: 0.03, roughness: 0.85, metalness: 0.12 });

    const pedestalBase = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.25, 0.75, 8), stoneMat);
    pedestalBase.position.set(0, -0.95, 0);
    pedestalBase.receiveShadow = quality.shadows;
    scene.add(pedestalBase);

    const sanctuaryFloor = new THREE.Mesh(new THREE.PlaneGeometry(18, 18), stoneMat);
    sanctuaryFloor.rotation.x = -Math.PI / 2;
    sanctuaryFloor.position.y = -1.32;
    sanctuaryFloor.receiveShadow = quality.shadows;
    scene.add(sanctuaryFloor);

    [[-3.2, -2.6], [3.2, -2.6], [-3.8, 0.6], [3.8, 0.6]].forEach(([px, pz]) => {
        const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 4.4, 8), stoneMat);
        pillar.position.set(px, 0.85, pz);
        pillar.castShadow = quality.shadows;
        scene.add(pillar);
    });
    addContactShadow(scene, 1.9, -0.56);

    // Floating Crimson Embers + Swirling Smoke Shader Particles
    const emberCount = Math.round(180 * quality.particleScale);
    const pos = new Float32Array(emberCount * 3);
    const seeds = new Float32Array(emberCount);
    for (let i = 0; i < emberCount; i++) {
        pos[i * 3] = (Math.random() - 0.5) * 5.6;
        pos[i * 3 + 1] = Math.random() * 3.0 - 0.9;
        pos[i * 3 + 2] = (Math.random() - 0.5) * 4.2;
        seeds[i] = Math.random() * 6.28;
    }
    const emberGeo = new THREE.BufferGeometry();
    emberGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    emberGeo.setAttribute('aSeed', new THREE.BufferAttribute(seeds, 1));
    const emberUniforms = { uTime: { value: 0 } };
    const emberMat = new THREE.ShaderMaterial({
        uniforms: emberUniforms,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        vertexShader: `
            uniform float uTime;
            attribute float aSeed;
            varying float vAlpha;
            void main() {
                vec3 p = position;
                p.y = mod(p.y + uTime * 0.42 + aSeed, 3.2) - 0.9;
                p.x += sin(uTime * 1.3 + aSeed) * 0.16;
                vAlpha = 1.0 - smoothstep(0.6, 2.3, p.y);
                vec4 mv = modelViewMatrix * vec4(p, 1.0);
                gl_PointSize = (18.0 / -mv.z);
                gl_Position = projectionMatrix * mv;
            }
        `,
        fragmentShader: `
            varying float vAlpha;
            void main() {
                float d = length(gl_PointCoord - vec2(0.5));
                if (d > 0.5) discard;
                float glow = pow(1.0 - d * 2.0, 1.8);
                gl_FragColor = vec4(mix(vec3(0.47, 0.0, 0.0), vec3(1.0, 0.08, 0.15), glow), glow * vAlpha * 0.9);
            }
        `,
    });
    scene.add(new THREE.Points(emberGeo, emberMat));

    const smokeCount = Math.round(45 * quality.particleScale);
    const smokePos = new Float32Array(smokeCount * 3);
    for (let i = 0; i < smokeCount; i++) {
        smokePos[i * 3] = (Math.random() - 0.5) * 6.5;
        smokePos[i * 3 + 1] = Math.random() * 2.0 - 1.1;
        smokePos[i * 3 + 2] = (Math.random() - 0.5) * 4.5 - 0.5;
    }
    const smokeGeo = new THREE.BufferGeometry();
    smokeGeo.setAttribute('position', new THREE.BufferAttribute(smokePos, 3));
    const smokeMat = new THREE.PointsMaterial({ color: 0x350000, size: 0.75, transparent: true, opacity: 0.22, depthWrite: false });
    const smokePoints = new THREE.Points(smokeGeo, smokeMat);
    scene.add(smokePoints);

    const bookGroup = new THREE.Group();
    scene.add(bookGroup);

    const leatherBump = createNoiseBumpMap(128, 48);
    let leftCover = null, rightCover = null, leftPages = null, rightPages = null, flippingPage = null, gemstone = null;

    try {
        const gltf = await loadGlbAsset(`${staticUrl}models/arcane_book.glb`, reporter, 25, 85);
        gltf.scene.traverse((obj) => {
            if (obj.isMesh) {
                obj.castShadow = quality.shadows;
                obj.receiveShadow = quality.shadows;
            }
            if (obj.name === 'LeftCover') { leftCover = obj; obj.material.bumpMap = leatherBump; obj.material.bumpScale = 0.02; }
            if (obj.name === 'RightCover') { rightCover = obj; obj.material.bumpMap = leatherBump; obj.material.bumpScale = 0.02; }
            if (obj.name === 'LeftPages') leftPages = obj;
            if (obj.name === 'RightPages') rightPages = obj;
            if (obj.name === 'FlippingPage') flippingPage = obj;
            if (obj.name === 'CrimsonGemstone') gemstone = obj;
        });
        bookGroup.add(gltf.scene);
    } catch (e) {}

    // Crimson Energy Halo around book
    const energyRing = new THREE.Mesh(
        new THREE.TorusGeometry(1.55, 0.025, 12, 64),
        new THREE.MeshBasicMaterial({ color: 0xFF1525, transparent: true, opacity: 0.35 })
    );
    energyRing.rotation.x = Math.PI / 2;
    bookGroup.add(energyRing);

    // Scene 4: Owner's Name Formed by Crimson Particles
    const nameCloud = createNameParticleCloud(data.ownerName || 'PORTFOLIOX', 0xFF1525);
    nameCloud.visible = false;
    nameCloud.scale.setScalar(0.1);
    scene.add(nameCloud);

    let isBookOpen = false;
    const setBookPose = (open) => {
        isBookOpen = open;
        const angle = open ? 0.16 : 1.38;
        if (leftCover && rightCover) {
            if (window.gsap && !prefersReducedMotion()) {
                window.gsap.to(leftCover.rotation, { z: -angle, duration: 1.0, ease: 'power3.inOut' });
                window.gsap.to(rightCover.rotation, { z: angle, duration: 1.0, ease: 'power3.inOut' });
                if (leftPages) window.gsap.to(leftPages.rotation, { z: -angle * 0.75, duration: 1.0, ease: 'power3.inOut' });
                if (rightPages) window.gsap.to(rightPages.rotation, { z: angle * 0.75, duration: 1.0, ease: 'power3.inOut' });
            } else {
                leftCover.rotation.z = -angle;
                rightCover.rotation.z = angle;
            }
        }
    };
    setBookPose(false);

    // 4-Scene State Machine UI
    const sceneIntroEl = rootEl.querySelector('[data-magic-scene="intro"]');
    const sceneBookEl = rootEl.querySelector('[data-magic-scene="book"]');
    const sceneClosingEl = rootEl.querySelector('[data-magic-scene="closing"]');
    const statusEl = rootEl.querySelector('[data-magic-status]');

    const applyRealmFilter = (realm) => {
        rootEl.querySelectorAll('[data-realm-section]').forEach((sec) => {
            const tags = (sec.getAttribute('data-realm-section') || '').split(',');
            if (realm === 'all' || tags.includes(realm)) {
                sec.classList.remove('d-none');
            } else {
                sec.classList.add('d-none');
            }
        });
        if (flippingPage && window.gsap && !prefersReducedMotion()) {
            window.gsap.fromTo(flippingPage.rotation, { z: -2.4 }, { z: 0.2, duration: 0.85, ease: 'power2.inOut' });
        }
    };

    const goToScene = (sceneName, realm = 'all') => {
        if (sceneIntroEl) sceneIntroEl.classList.toggle('d-none', sceneName !== 'intro');
        if (sceneBookEl) sceneBookEl.classList.toggle('d-none', sceneName !== 'book');
        if (sceneClosingEl) sceneClosingEl.classList.toggle('d-none', sceneName !== 'closing');

        if (sceneName === 'intro') {
            setBookPose(false);
            nameCloud.visible = false;
            applyRealmFilter('all');
            if (window.gsap) window.gsap.to(camera.position, { x: 0, y: 2.75, z: 5.2, duration: 0.9 });
            if (statusEl) statusEl.textContent = 'Scene 1 · Sanctuary Introduction';
        } else if (sceneName === 'book') {
            setBookPose(true);
            nameCloud.visible = false;
            applyRealmFilter(realm);
            if (window.gsap) window.gsap.to(camera.position, { x: 0, y: 2.2, z: 3.4, duration: 0.95, ease: 'power2.out' });
            if (statusEl) statusEl.textContent = realm === 'all' ? 'Scene 2 · Choose Developer or Talents' : `Scene 3 · ${realm.toUpperCase()} Realm`;
        } else if (sceneName === 'closing') {
            setBookPose(false);
            applyRealmFilter('closing');
            nameCloud.visible = true;
            if (window.gsap) {
                window.gsap.to(camera.position, { x: 0, y: 2.1, z: 4.3, duration: 1.0 });
                window.gsap.to(nameCloud.scale, { x: 1, y: 1, z: 1, duration: 1.1, ease: 'back.out(1.4)' });
            } else {
                nameCloud.scale.setScalar(1);
            }
            if (statusEl) statusEl.textContent = 'Scene 4 · Tome Sealed — Contact';
        }
    };

    rootEl.querySelectorAll('[data-magic-enter]').forEach((btn) => {
        btn.addEventListener('click', () => goToScene('book', 'all'));
    });

    rootEl.querySelectorAll('[data-magic-select-realm]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const r = btn.getAttribute('data-magic-select-realm');
            goToScene('book', r);
        });
    });

    rootEl.querySelectorAll('[data-magic-close-tome]').forEach((btn) => {
        btn.addEventListener('click', () => goToScene('closing', 'closing'));
    });

    rootEl.querySelectorAll('[data-magic-reset]').forEach((btn) => {
        btn.addEventListener('click', () => goToScene('intro', 'all'));
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onCanvasClick = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(bookGroup.children, true);
        if (hits.length) {
            if (!isBookOpen) goToScene('book', 'all');
            else if (hits[0].object === leftCover || hits[0].object === leftPages) goToScene('book', 'developer');
            else if (hits[0].object === rightCover || hits[0].object === rightPages) goToScene('book', 'talents');
            else goToScene('book', 'all');
        }
    };
    canvas.addEventListener('click', onCanvasClick);

    const bookBtn = rootEl.querySelector('[data-magic-toggle-book]');
    if (bookBtn) bookBtn.addEventListener('click', () => goToScene(isBookOpen ? 'closing' : 'book', 'all'));

    const pageTurnBtn = rootEl.querySelector('[data-magic-turn-page]');
    if (pageTurnBtn && flippingPage) {
        pageTurnBtn.addEventListener('click', () => {
            if (!isBookOpen) goToScene('book', 'all');
            if (window.gsap) window.gsap.fromTo(flippingPage.rotation, { z: -2.4 }, { z: 0.2, duration: 0.85, ease: 'power2.inOut' });
        });
    }

    const cleanupScroll = initCinematicScroll(rootEl, camera, 5.0, () => goToScene('book', 'all'));

    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        emberUniforms.uTime.value = elapsed;
        if (!prefersReducedMotion()) {
            bookGroup.position.y = Math.sin(elapsed * 1.1) * 0.08;
            energyRing.rotation.z = elapsed * 0.35;
            energyRing.material.opacity = isBookOpen ? 0.55 : 0.25;
            smokePoints.rotation.y = elapsed * 0.06;
            if (gemstone) gemstone.rotation.y = elapsed * 0.9;
            if (nameCloud.visible) nameCloud.rotation.y = Math.sin(elapsed * 0.6) * 0.14;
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
