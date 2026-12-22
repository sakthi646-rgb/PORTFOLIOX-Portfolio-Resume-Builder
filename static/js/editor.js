(function () {
    document.addEventListener('DOMContentLoaded', function () {
        const editorRoot = document.getElementById('pxLiveEditor');
        if (!editorRoot) return;

        const autosaveUrl = editorRoot.getAttribute('data-autosave-url');
        const reorderUrl = editorRoot.getAttribute('data-reorder-url');
        const resetUrl = editorRoot.getAttribute('data-reset-url');
        const csrfToken = editorRoot.getAttribute('data-csrf');

        const statusBadge = document.getElementById('pxSaveStatus');
        const previewContainer = document.getElementById('pxPreviewContent');
        const previewFrame = document.getElementById('pxPreviewFrame');
        const previewStage = document.getElementById('pxPreviewStage');

        let isDirty = false;
        let isSaving = false;
        let debounceTimer = null;

        function setStatus(state, text) {
            if (!statusBadge) return;
            statusBadge.className = 'badge ';
            if (state === 'saving') {
                statusBadge.className += 'bg-warning text-dark';
            } else if (state === 'error') {
                statusBadge.className += 'bg-danger text-white';
            } else {
                statusBadge.className += 'bg-success text-white';
            }
            statusBadge.textContent = text;
        }

        window.addEventListener('beforeunload', function (e) {
            if (isDirty || isSaving) {
                e.preventDefault();
                e.returnValue = '';
            }
        });

        function collectPayload() {
            const payload = {};
            editorRoot.querySelectorAll('[data-autosave-field]').forEach((el) => {
                const field = el.getAttribute('data-autosave-field');
                if (el.type === 'checkbox') {
                    payload[field] = el.checked;
                } else {
                    payload[field] = el.value;
                }
            });
            return payload;
        }

        async function runAutosave() {
            clearTimeout(debounceTimer);
            isSaving = true;
            setStatus('saving', 'Saving...');
            try {
                const res = await fetch(autosaveUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken,
                    },
                    body: JSON.stringify(collectPayload()),
                });
                const data = await res.json();
                if (!res.ok || data.status !== 'saved') {
                    isSaving = false;
                    setStatus('error', 'Save failed - check fields');
                    return;
                }
                isDirty = false;
                isSaving = false;
                if (previewContainer && data.preview_html) {
                    if (window.PX3D && typeof window.PX3D.disposeAll === 'function') {
                        window.PX3D.disposeAll(previewContainer);
                    }
                    previewContainer.innerHTML = data.preview_html;
                    if (window.PX3D && typeof window.PX3D.mountAll === 'function') {
                        window.PX3D.mountAll(previewContainer);
                    }
                }
                setStatus('saved', 'Saved ' + (data.updated_at || ''));
            } catch (err) {
                isSaving = false;
                setStatus('error', 'Network error while saving');
            }
        }

        function scheduleAutosave() {
            isDirty = true;
            setStatus('saving', 'Pending save...');
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(runAutosave, 650);
        }

        editorRoot.querySelectorAll('[data-autosave-field]').forEach((el) => {
            const evtName = (el.type === 'checkbox' || el.tagName === 'SELECT' || el.type === 'color') ? 'change' : 'input';
            el.addEventListener(evtName, function () {
                // Instant color feedback in preview before server roundtrip
                if (el.getAttribute('data-autosave-field') === 'primary_color') {
                    const tplRoot = previewContainer ? previewContainer.querySelector('.pt-root') : null;
                    if (tplRoot) tplRoot.style.setProperty('--tpl-primary', el.value);
                }
                if (el.getAttribute('data-autosave-field') === 'secondary_color') {
                    const tplRoot = previewContainer ? previewContainer.querySelector('.pt-root') : null;
                    if (tplRoot) tplRoot.style.setProperty('--tpl-secondary', el.value);
                }
                scheduleAutosave();
            });
        });

        // Viewport switches
        document.querySelectorAll('[data-viewport]').forEach((btn) => {
            btn.addEventListener('click', function () {
                const mode = btn.getAttribute('data-viewport');
                document.querySelectorAll('[data-viewport]').forEach((b) => b.classList.remove('active'));
                btn.classList.add('active');
                if (!previewFrame) return;
                previewFrame.classList.remove('viewport-desktop', 'viewport-tablet', 'viewport-mobile');
                previewFrame.classList.add('viewport-' + mode);
                setTimeout(() => window.dispatchEvent(new Event('resize')), 260);
            });
        });

        // Fullscreen preview toggle
        const fsBtn = document.getElementById('pxFullscreenBtn');
        if (fsBtn && previewStage) {
            fsBtn.addEventListener('click', function () {
                previewStage.classList.toggle('fullscreen');
                const isFs = previewStage.classList.contains('fullscreen');
                fsBtn.innerHTML = isFs ? '<i class="bi bi-fullscreen-exit"></i> Exit' : '<i class="bi bi-fullscreen"></i> Fullscreen';
                setTimeout(() => window.dispatchEvent(new Event('resize')), 120);
            });
        }

        // Reset customization
        const resetBtn = document.getElementById('pxResetCustomizationBtn');
        if (resetBtn) {
            resetBtn.addEventListener('click', async function () {
                if (!window.confirm('Reset template, colors, and section layout back to defaults?')) return;
                setStatus('saving', 'Resetting...');
                try {
                    const res = await fetch(resetUrl, {
                        method: 'POST',
                        headers: { 'X-CSRFToken': csrfToken },
                    });
                    const data = await res.json();
                    if (res.ok && data.status === 'reset') {
                        const primaryEl = editorRoot.querySelector('[data-autosave-field="primary_color"]');
                        const secondaryEl = editorRoot.querySelector('[data-autosave-field="secondary_color"]');
                        const tplEl = editorRoot.querySelector('[data-autosave-field="selected_template"]');
                        if (primaryEl) primaryEl.value = data.primary_color;
                        if (secondaryEl) secondaryEl.value = data.secondary_color;
                        if (tplEl && data.selected_template) {
                            Array.from(tplEl.options).forEach((opt) => {
                                if (opt.getAttribute('data-identifier') === data.selected_template) {
                                    tplEl.value = opt.value;
                                }
                            });
                        }
                        if (previewContainer && data.preview_html) {
                            if (window.PX3D && typeof window.PX3D.disposeAll === 'function') {
                                window.PX3D.disposeAll(previewContainer);
                            }
                            previewContainer.innerHTML = data.preview_html;
                            if (window.PX3D && typeof window.PX3D.mountAll === 'function') {
                                window.PX3D.mountAll(previewContainer);
                            }
                        }
                        isDirty = false;
                        setStatus('saved', 'Reset to defaults');
                    }
                } catch (err) {
                    setStatus('error', 'Failed to reset');
                }
            });
        }

        // Section drag-and-drop & visibility toggle
        const sectionList = document.getElementById('pxSectionList');
        let draggedItem = null;

        async function saveSectionsOrder() {
            if (!sectionList || !reorderUrl) return;
            const sections = Array.from(sectionList.querySelectorAll('.px-section-item')).map((el) => ({
                section_name: el.getAttribute('data-section'),
                is_visible: el.querySelector('.px-section-toggle').checked,
            }));
            setStatus('saving', 'Updating layout...');
            try {
                const res = await fetch(reorderUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken,
                    },
                    body: JSON.stringify({ sections }),
                });
                const data = await res.json();
                if (res.ok && data.preview_html && previewContainer) {
                    if (window.PX3D && typeof window.PX3D.disposeAll === 'function') {
                        window.PX3D.disposeAll(previewContainer);
                    }
                    previewContainer.innerHTML = data.preview_html;
                    if (window.PX3D && typeof window.PX3D.mountAll === 'function') {
                        window.PX3D.mountAll(previewContainer);
                    }
                    setStatus('saved', 'Layout saved');
                }
            } catch (err) {
                setStatus('error', 'Layout save failed');
            }
        }

        if (sectionList) {
            sectionList.querySelectorAll('.px-section-item').forEach((item) => {
                item.addEventListener('dragstart', function () {
                    draggedItem = item;
                    item.classList.add('dragging');
                });
                item.addEventListener('dragend', function () {
                    item.classList.remove('dragging');
                    draggedItem = null;
                    saveSectionsOrder();
                });
                item.addEventListener('dragover', function (e) {
                    e.preventDefault();
                    if (!draggedItem || draggedItem === item) return;
                    const rect = item.getBoundingClientRect();
                    const after = (e.clientY - rect.top) > (rect.height / 2);
                    if (after) {
                        item.after(draggedItem);
                    } else {
                        item.before(draggedItem);
                    }
                });
                const toggle = item.querySelector('.px-section-toggle');
                if (toggle) {
                    toggle.addEventListener('change', saveSectionsOrder);
                }
                const upBtn = item.querySelector('.px-move-up');
                const downBtn = item.querySelector('.px-move-down');
                if (upBtn) {
                    upBtn.addEventListener('click', function () {
                        if (item.previousElementSibling) {
                            item.previousElementSibling.before(item);
                            saveSectionsOrder();
                        }
                    });
                }
                if (downBtn) {
                    downBtn.addEventListener('click', function () {
                        if (item.nextElementSibling) {
                            item.nextElementSibling.after(item);
                            saveSectionsOrder();
                        }
                    });
                }
            });
        }
    });
})();
