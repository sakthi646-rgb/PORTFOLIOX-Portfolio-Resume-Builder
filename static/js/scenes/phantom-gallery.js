import {
    THREE,
    createRenderer,
    createRenderPipeline,
    applyRoomEnvironment,
    createLoadingReporter,
    createProjectArtTexture,
    createMarbleTextures,
    initCinematicScroll,
    disposeThreeScene,
    startLoopWithVisibilityAndResize,
    prefersReducedMotion,
    getQualityConfig,
} from './_shared3d.js';

export async function mount(stageEl, { rootEl, data, qualityLevel }) {
    const quality = getQualityConfig(qualityLevel);
    const canvas = stageEl.querySelector('.pt-3d-canvas');
    const reporter = createLoadingReporter(stageEl);
    reporter.setProgress(25);

    const renderer = createRenderer(canvas, stageEl, { shadows: true, quality });
    const scene = new THREE.Scene();
    const disposeEnv = applyRoomEnvironment(renderer, scene, 0.75, quality);

    const camera = new THREE.PerspectiveCamera(46, stageEl.clientWidth / stageEl.clientHeight, 0.1, 60);
    camera.position.set(0, 0.25, 5.4);

    const pipeline = createRenderPipeline(renderer, scene, camera, stageEl, quality);

    scene.add(new THREE.AmbientLight(0x280406, 0.5));
    const spotA = new THREE.SpotLight(0xFF1525, 9.5, 20, 0.6, 0.5);
    spotA.position.set(-2.5, 3.2, 3.5);
    spotA.castShadow = quality.shadows;
    scene.add(spotA);
    const spotB = new THREE.SpotLight(0xB80000, 8.5, 20, 0.6, 0.5);
    spotB.position.set(2.5, 3.2, 3.5);
    scene.add(spotB);

    const marble = createMarbleTextures();
    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(16, 12),
        new THREE.MeshStandardMaterial({ map: marble.map, metalness: 0.9, roughness: 0.12 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -1.25;
    floor.receiveShadow = quality.shadows;
    scene.add(floor);

    [-4.0, 4.0].forEach((px) => {
        const pillar = new THREE.Mesh(
            new THREE.BoxGeometry(0.45, 4.0, 0.45),
            new THREE.MeshStandardMaterial({ color: 0x090909, metalness: 0.75, roughness: 0.3 })
        );
        pillar.position.set(px, 0.75, -1.5);
        scene.add(pillar);
    });

    const projects = (data.projects && data.projects.length ? data.projects : [
        { title: 'Exhibition Piece 01', techs: ['Creative', '3D'], description: 'Visual exhibition piece.', image: '' },
        { title: 'Exhibition Piece 02', techs: ['Design', 'WebGL'], description: 'Architectural photography.', image: '' },
        { title: 'Exhibition Piece 03', techs: ['Art', 'Motion'], description: 'Cinematic visual direction.', image: '' },
    ]).slice(0, 4);

    const frames = [];
    const texLoader = new THREE.TextureLoader();

    projects.forEach((proj, idx) => {
        const frameGroup = new THREE.Group();
        const x = (idx - (projects.length - 1) / 2) * 1.75;
        const z = idx % 2 === 0 ? 0.25 : -0.35;
        frameGroup.position.set(x, (idx % 2 === 0 ? 0.14 : -0.14), z);
        frameGroup.rotation.y = (idx - (projects.length - 1) / 2) * -0.14;

        const border = new THREE.Mesh(
            new THREE.BoxGeometry(1.48, 1.06, 0.08),
            new THREE.MeshStandardMaterial({ color: 0x080808, metalness: 0.85, roughness: 0.22 })
        );
        border.castShadow = quality.shadows;
        frameGroup.add(border);

        const artTex = proj.image
            ? texLoader.load(proj.image)
            : createProjectArtTexture(proj.title, proj.techs || [], '#FF1525', '#350000');
        const artwork = new THREE.Mesh(new THREE.PlaneGeometry(1.34, 0.92), new THREE.MeshBasicMaterial({ map: artTex }));
        artwork.position.z = 0.045;
        artwork.userData = { project: proj, framePos: [x, 0.2, z + 2.4] };
        frameGroup.add(artwork);

        scene.add(frameGroup);
        frames.push(artwork);
    });

    let currentIndex = -1;
    const focusFrame = (idx) => {
        if (!frames.length) return;
        currentIndex = (idx + frames.length) % frames.length;
        const [fx, fy, fz] = frames[currentIndex].userData.framePos;
        if (window.gsap) {
            window.gsap.to(camera.position, { x: fx, y: fy, z: fz, duration: 0.8, ease: 'power2.out' });
        }
    };

    rootEl.querySelectorAll('[data-gallery-walk]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const dir = btn.getAttribute('data-gallery-walk');
            if (dir === 'next') focusFrame(currentIndex + 1);
            else if (dir === 'prev') focusFrame(currentIndex - 1);
            else if (window.gsap) {
                currentIndex = -1;
                window.gsap.to(camera.position, { x: 0, y: 0.25, z: 5.4, duration: 0.8, ease: 'power2.out' });
            }
        });
    });

    const lightbox = rootEl.querySelector('.pt-studio-lightbox');
    const lbTitle = rootEl.querySelector('[data-lb-title]');
    const lbDesc = rootEl.querySelector('[data-lb-desc]');
    const lbImg = rootEl.querySelector('[data-lb-img]');
    const lbTech = rootEl.querySelector('[data-lb-tech]');
    const lbClose = rootEl.querySelector('[data-lb-close]');

    const openLightbox = (proj) => {
        if (!lightbox || !proj) return;
        if (lbTitle) lbTitle.textContent = proj.title || '';
        if (lbDesc) lbDesc.textContent = proj.description || '';
        if (lbTech) lbTech.textContent = (proj.techs || []).join(' · ');
        if (lbImg) {
            if (proj.image) {
                lbImg.src = proj.image;
                lbImg.classList.remove('d-none');
            } else {
                const art = createProjectArtTexture(proj.title, proj.techs || [], '#FF1525', '#350000');
                lbImg.src = art.image.toDataURL();
                lbImg.classList.remove('d-none');
                art.dispose();
            }
        }
        lightbox.classList.add('is-open');
    };

    if (lbClose && lightbox) {
        lbClose.addEventListener('click', () => lightbox.classList.remove('is-open'));
        lightbox.addEventListener('click', (e) => { if (e.target === lightbox) lightbox.classList.remove('is-open'); });
    }

    rootEl.querySelectorAll('[data-studio-inspect]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.getAttribute('data-studio-inspect') || '0', 10);
            openLightbox(projects[idx] || projects[0]);
        });
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onCanvasClick = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(frames, false);
        if (hits.length) openLightbox(hits[0].object.userData.project);
    };
    canvas.addEventListener('click', onCanvasClick);

    let targetX = 0, targetY = 0;
    const onMove = (e) => {
        if (currentIndex >= 0) return;
        const rect = stageEl.getBoundingClientRect();
        targetX = ((e.clientX - rect.left) / rect.width - 0.5) * 1.4;
        targetY = ((e.clientY - rect.top) / rect.height - 0.5) * -0.7;
    };
    stageEl.addEventListener('pointermove', onMove, { passive: true });

    const cleanupScroll = initCinematicScroll(rootEl, camera, 5.4);
    reporter.finish();

    const stopLoop = startLoopWithVisibilityAndResize(stageEl, camera, renderer, pipeline, (elapsed) => {
        if (!prefersReducedMotion()) {
            if (currentIndex < 0) {
                camera.position.x += (targetX - camera.position.x) * 0.05;
                camera.position.y += (targetY + 0.25 - camera.position.y) * 0.05;
            }
            camera.lookAt(currentIndex >= 0 ? frames[currentIndex].parent.position.x : 0, 0, 0);
            frames.forEach((f, idx) => {
                f.parent.position.y = (idx % 2 === 0 ? 0.14 : -0.14) + Math.sin(elapsed * 1.2 + idx) * 0.06;
            });
        }
        pipeline.render();
    });

    return () => {
        stopLoop();
        cleanupScroll();
        canvas.removeEventListener('click', onCanvasClick);
        stageEl.removeEventListener('pointermove', onMove);
        disposeThreeScene({ renderer, scene, pipeline, extraDisposables: [disposeEnv] });
    };
}
