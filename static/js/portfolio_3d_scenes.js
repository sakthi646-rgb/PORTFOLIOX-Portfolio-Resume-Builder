/**
 * Lazy-loading 3D WebGL Scene Manager with Adaptive Graphics Quality & Muted-by-Default Audio.
 */
import { getGraphicsQuality, setGraphicsQuality, initAmbientAudioToggle } from './scenes/_shared3d.js';

const activeDisposers = new WeakMap();

const SCENE_MODULES = {
    'dark-magic': './scenes/dark-magic.js',
    'cosmic-orbit': './scenes/cosmic-orbit.js',
    'neural-core': './scenes/neural-core.js',
    'crimson-workspace': './scenes/crimson-workspace.js',
    'liquid-blood': './scenes/liquid-blood.js',
    'cyber-nexus': './scenes/cyber-nexus.js',
    'minimal-luxury': './scenes/minimal-luxury.js',
    'phantom-gallery': './scenes/phantom-gallery.js',
};

function hasWebGL() {
    try {
        const c = document.createElement('canvas');
        return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')));
    } catch (e) {
        return false;
    }
}

function readSceneData(rootEl) {
    const dataScript = rootEl.querySelector('.pt-3d-data');
    if (!dataScript) return {};
    try {
        return JSON.parse(dataScript.textContent || '{}');
    } catch (e) {
        return {};
    }
}

export function disposeAll(container = document) {
    container.querySelectorAll('[data-px-3d-stage]').forEach((stageEl) => {
        const disposeFn = activeDisposers.get(stageEl);
        if (typeof disposeFn === 'function') {
            try { disposeFn(); } catch (e) {}
            activeDisposers.delete(stageEl);
        }
    });
}

export async function mountAll(container = document) {
    const stages = container.querySelectorAll('[data-px-3d-stage]');
    if (!stages.length) return;

    const staticUrl = document.body.getAttribute('data-static-url') || '/static/';
    const webglOk = hasWebGL();
    const qualityLevel = getGraphicsQuality();

    document.querySelectorAll('[data-px-quality-select]').forEach((sel) => {
        sel.value = qualityLevel;
        if (!sel.dataset.bound) {
            sel.dataset.bound = '1';
            sel.addEventListener('change', () => {
                setGraphicsQuality(sel.value);
                disposeAll(document);
                mountAll(document);
            });
        }
    });

    for (const stageEl of stages) {
        if (activeDisposers.has(stageEl)) continue;
        const tplId = stageEl.getAttribute('data-px-3d-stage');
        const modulePath = SCENE_MODULES[tplId];
        if (!modulePath) continue;

        const rootEl = stageEl.closest('.pt-root') || container;
        const fallbackEl = stageEl.querySelector('.pt-webgl-fallback');
        const loaderEl = stageEl.querySelector('.pt-3d-loader');

        if (!webglOk) {
            if (loaderEl) loaderEl.classList.add('is-loaded');
            if (fallbackEl) fallbackEl.classList.remove('d-none');
            continue;
        }

        try {
            const mod = await import(modulePath);
            if (typeof mod.mount === 'function') {
                const data = readSceneData(rootEl);
                const sceneDispose = await mod.mount(stageEl, { staticUrl, rootEl, data, qualityLevel });
                const audioDispose = initAmbientAudioToggle(rootEl);
                activeDisposers.set(stageEl, () => {
                    if (typeof audioDispose === 'function') audioDispose();
                    if (typeof sceneDispose === 'function') sceneDispose();
                });
            }
        } catch (err) {
            if (loaderEl) loaderEl.classList.add('is-loaded');
            if (fallbackEl) fallbackEl.classList.remove('d-none');
        }
    }
}

window.PX3D = { mountAll, disposeAll };

document.addEventListener('DOMContentLoaded', () => {
    mountAll(document);
});
