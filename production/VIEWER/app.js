/* 3UBE (153-252) Offline Interactive Assembly & Inspection Viewer
 * Pure client-side Three.js (Z-up, 1 unit = 1 mm). Zero backend, zero CDN, file:// compatible.
 */
(function () {
  "use strict";

  const DATA = window.SCIOLY_VIEWER_DATA;
  if (!DATA) {
    document.body.innerHTML = "<p style='padding:20px;color:#f87171'>Missing scene_data.js</p>";
    return;
  }

  // Use native CAD / PDB Z-up coordinate system everywhere (r147 DefaultUp / r152+ DEFAULT_UP)
  (THREE.Object3D.DefaultUp || THREE.Object3D.DEFAULT_UP).set(0, 0, 1);

  const STORAGE_KEY = "sciolypmo_3ube_checklist_v1";
  const canvas = document.getElementById("canvas3d");
  const viewportWrap = document.getElementById("viewport-wrap");
  const labelsLayer = document.getElementById("labels-layer");

  // ---------------------------------------------------------------------------
  // Renderer, Scene, Lights & Dual Camera (Perspective + Orthographic)
  // ---------------------------------------------------------------------------
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputEncoding = THREE.sRGBEncoding;

  const scene = new THREE.Scene();

  const hemiLight = new THREE.HemisphereLight(0xf1f5f9, 0x1e293b, 0.85);
  hemiLight.position.set(120, 80, 260);
  scene.add(hemiLight);

  const keyLight = new THREE.DirectionalLight(0xffffff, 0.85);
  keyLight.position.set(220, -180, 320);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.42);
  fillLight.position.set(-180, 240, 180);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xfde68a, 0.25);
  rimLight.position.set(120, 260, -120);
  scene.add(rimLight);

  const center = new THREE.Vector3(DATA.meta.centroid[0], DATA.meta.centroid[1], DATA.meta.centroid[2] - 8);
  const perspCam = new THREE.PerspectiveCamera(40, 1, 1, 2500);
  perspCam.up.set(0, 0, 1);

  const orthoFrustum = 185;
  const orthoCam = new THREE.OrthographicCamera(-orthoFrustum, orthoFrustum, orthoFrustum, -orthoFrustum, -1200, 2500);
  orthoCam.up.set(0, 0, 1);

  let activeCam = perspCam;
  let currentViewMode = "persp";

  let controls = null;
  function attachControls(cam, enableRotate) {
    const prevTarget = controls ? controls.target.clone() : center.clone();
    if (controls) controls.dispose();
    controls = new THREE.OrbitControls(cam, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.screenSpacePanning = true;
    controls.enableRotate = enableRotate;
    controls.mouseButtons = {
      LEFT: enableRotate ? THREE.MOUSE.ROTATE : THREE.MOUSE.PAN,
      MIDDLE: THREE.MOUSE.DOLLY,
      RIGHT: THREE.MOUSE.PAN,
    };
    controls.minDistance = 25;
    controls.maxDistance = 900;
    controls.target.copy(prevTarget);
    controls.update();
  }

  // Reference Grid on Z = -7 mm (baseboard table plane)
  const gridHelper = new THREE.GridHelper(320, 16, 0x334155, 0x1e293b);
  gridHelper.rotation.x = Math.PI / 2;
  gridHelper.position.set(118, 81, -7.05);
  scene.add(gridHelper);

  // Subtle XYZ origin axes triad at (0, 0, -7)
  const axesHelper = new THREE.AxesHelper(24);
  axesHelper.position.set(-6, -6, -7.0);
  scene.add(axesHelper);

  // ---------------------------------------------------------------------------
  // Decode Base64 Indexed Meshes from Existing Read-Only STLs
  // ---------------------------------------------------------------------------
  function b64ToBytes(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return bytes;
  }

  const geometryCache = new Map();
  function getGeometry(meshKey) {
    if (geometryCache.has(meshKey)) return geometryCache.get(meshKey);
    const m = DATA.meshes[meshKey];
    const posBytes = b64ToBytes(m.positionsB64);
    const idxBytes = b64ToBytes(m.indicesB64);
    const positions = new Float32Array(posBytes.buffer, posBytes.byteOffset, posBytes.byteLength / 4);
    const indices = new Uint32Array(idxBytes.buffer, idxBytes.byteOffset, idxBytes.byteLength / 4);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geo.setIndex(new THREE.BufferAttribute(indices, 1));
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    geometryCache.set(meshKey, geo);
    return geo;
  }

  // ---------------------------------------------------------------------------
  // Scene Groups & Layer Registry
  // ---------------------------------------------------------------------------
  const layers = {
    backbone: new THREE.Group(),
    model_endcaps: new THREE.Group(),
    model_f05: new THREE.Group(),
    model_f06: new THREE.Group(),
    model_f07: new THREE.Group(),
    jig_base: new THREE.Group(),
    jig_lower: new THREE.Group(),
    jig_upper: new THREE.Group(),
    jig_mandrel: new THREE.Group(),
  };
  Object.values(layers).forEach((g) => scene.add(g));
  layers.jig_mandrel.visible = false; // toggled on via layer switch or Step 2

  const ticksGroup = new THREE.Group();
  layers.backbone.add(ticksGroup);

  const explodeLinesGroup = new THREE.Group();
  scene.add(explodeLinesGroup);

  const landmarksGroup = new THREE.Group();
  landmarksGroup.visible = false;
  scene.add(landmarksGroup);

  // ---------------------------------------------------------------------------
  // Build F01 Backbone Reference (11.8 mm OD Gray Tube + Residue Ring Ticks)
  // ---------------------------------------------------------------------------
  const resVecs = DATA.backbone.residues.map((r) => new THREE.Vector3(r.pos[0], r.pos[1], r.pos[2]));
  const backboneCurve = new THREE.CatmullRomCurve3(resVecs, false, "centripetal", 0.5);
  const backboneGeo = new THREE.TubeGeometry(backboneCurve, 420, DATA.backbone.radiusMm, 18, false);
  const backboneMat = new THREE.MeshStandardMaterial({
    color: 0x9ca3af,
    roughness: 0.72,
    metalness: 0.08,
  });
  const backboneMesh = new THREE.Mesh(backboneGeo, backboneMat);
  backboneMesh.userData.partId = "model_f01_backbone";
  layers.backbone.add(backboneMesh);

  // C-alpha residue ticks along F01 (20 mm pitch; gold rings at 20 jig stations, darker rings every 10th)
  const tickGeoSmall = new THREE.CylinderGeometry(DATA.backbone.radiusMm + 0.16, DATA.backbone.radiusMm + 0.16, 0.7, 16, 1, true);
  const tickGeoMajor = new THREE.CylinderGeometry(DATA.backbone.radiusMm + 0.28, DATA.backbone.radiusMm + 0.28, 1.5, 16, 1, true);
  const matTickStd = new THREE.MeshBasicMaterial({ color: 0x1f2937, side: THREE.DoubleSide });
  const matTickTen = new THREE.MeshBasicMaterial({ color: 0x0f172a, side: THREE.DoubleSide });
  const matTickStation = new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide });
  const yAxis = new THREE.Vector3(0, 1, 0);

  DATA.backbone.residues.forEach((r, idx) => {
    const p = resVecs[idx];
    const pPrev = resVecs[Math.max(0, idx - 1)];
    const pNext = resVecs[Math.min(resVecs.length - 1, idx + 1)];
    const tang = new THREE.Vector3().subVectors(pNext, pPrev).normalize();
    const isStation = Boolean(r.tower);
    const isTen = (r.seq - 153) % 10 === 0;
    const ring = new THREE.Mesh(
      isStation || isTen ? tickGeoMajor : tickGeoSmall,
      isStation ? matTickStation : isTen ? matTickTen : matTickStd
    );
    ring.position.copy(p);
    ring.quaternion.setFromUnitVectors(yAxis, tang);
    ticksGroup.add(ring);
  });

  // ---------------------------------------------------------------------------
  // Instantiate All 34 Individually Selectable Printed Hardware Parts
  // ---------------------------------------------------------------------------
  const partRegistry = new Map();
  const pickables = [backboneMesh];

  // Register F01 backbone as selectable too
  partRegistry.set("model_f01_backbone", {
    meta: {
      id: "model_f01_backbone",
      code: "F01 BACKBONE",
      name: "F01 Hand-Folded Gray Flexible Backbone (TRP 153–VAL 252)",
      kind: "model",
      layer: "backbone",
      plate: "NOT 3D-Printed (Physical Stock)",
      material: "Aluminum armature wire + 10 mm silicone tube + gray self-fusing tape (11.3–11.9 mm straight, ~11.8 mm bent)",
      markMm: null,
      residue: null,
      labelPos: [DATA.meta.centroid[0], DATA.meta.centroid[1], DATA.meta.centroid[2] + 30],
      notes: "2000.0 mm continuous backbone (20 mm/residue). Cyan rings = 20 jig stations; dark bands = every 10th residue.",
    },
    mesh: backboneMesh,
    group: layers.backbone,
    basePos: new THREE.Vector3(0, 0, 0),
    explodeMap: { jig: new THREE.Vector3(0, 0, 38), all: new THREE.Vector3(0, 0, 0) },
    userHidden: false,
    origColor: new THREE.Color(0x9ca3af),
  });

  DATA.parts.forEach((p) => {
    const geo = getGeometry(p.meshKey);
    const baseColor = new THREE.Color(p.colorHex);
    const mat = new THREE.MeshStandardMaterial({
      color: baseColor,
      roughness: p.kind === "aid" ? 0.65 : 0.42,
      metalness: p.kind === "aid" ? 0.05 : 0.08,
      transparent: false,
      opacity: 1.0,
    });
    const mesh = new THREE.Mesh(geo, mat);

    const mat4 = new THREE.Matrix4().fromArray(p.matrix);
    const pos = new THREE.Vector3();
    const quat = new THREE.Quaternion();
    const scl = new THREE.Vector3();
    mat4.decompose(pos, quat, scl);

    const holder = new THREE.Group();
    holder.position.copy(pos);
    holder.quaternion.copy(quat);
    holder.scale.copy(scl);
    holder.add(mesh);
    mesh.userData.partId = p.id;

    layers[p.layer].add(holder);
    pickables.push(mesh);

    const explodeMap = {};
    Object.entries(p.explode || {}).forEach(([k, arr]) => {
      explodeMap[k] = new THREE.Vector3(arr[0], arr[1], arr[2]);
    });

    // Trajectory guide line (shown while exploded > 2%)
    const lineGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
    const lineMat = new THREE.LineDashedMaterial({
      color: p.kind === "aid" ? 0xf59e0b : 0x38bdf8,
      dashSize: 3,
      gapSize: 2,
      transparent: true,
      opacity: 0.78,
    });
    const line = new THREE.Line(lineGeo, lineMat);
    line.visible = false;
    explodeLinesGroup.add(line);

    partRegistry.set(p.id, {
      meta: p,
      mesh,
      group: holder,
      basePos: pos.clone(),
      anchorWorld: new THREE.Vector3(p.labelPos[0], p.labelPos[1], p.labelPos[2]),
      explodeMap,
      guideLine: line,
      userHidden: false,
      origColor: baseColor.clone(),
    });
  });

  // ---------------------------------------------------------------------------
  // 12 Caliper Landmark Dimension Lines
  // ---------------------------------------------------------------------------
  const landmarkObjs = [];
  DATA.landmarks.forEach((lm) => {
    const p1 = new THREE.Vector3(lm.p1[0], lm.p1[1], lm.p1[2]);
    const p2 = new THREE.Vector3(lm.p2[0], lm.p2[1], lm.p2[2]);
    const geo = new THREE.BufferGeometry().setFromPoints([p1, p2]);
    const mat = new THREE.LineBasicMaterial({
      color: lm.primaryGauge ? 0x38bdf8 : 0x94a3b8,
      transparent: true,
      opacity: lm.primaryGauge ? 0.95 : 0.65,
    });
    const line = new THREE.Line(geo, mat);
    landmarksGroup.add(line);

    const endGeo = new THREE.SphereGeometry(2.1, 10, 10);
    const endMat = new THREE.MeshBasicMaterial({ color: lm.primaryGauge ? 0x38bdf8 : 0xcbd5e1 });
    const s1 = new THREE.Mesh(endGeo, endMat); s1.position.copy(p1);
    const s2 = new THREE.Mesh(endGeo, endMat); s2.position.copy(p2);
    landmarksGroup.add(s1, s2);

    landmarkObjs.push({
      lm,
      line,
      mid: new THREE.Vector3().addVectors(p1, p2).multiplyScalar(0.5),
    });
  });

  // ---------------------------------------------------------------------------
  // Exploded View Engine
  // ---------------------------------------------------------------------------
  let explodeMode = "all";
  let explodeFactor = 0.0;
  let targetExplodeFactor = 0.0;

  function applyExplode(val) {
    explodeFactor = val;
    document.getElementById("explode-slider").value = String(Math.round(val * 100));
    document.getElementById("explode-val").textContent = `${Math.round(val * 100)}%`;

    partRegistry.forEach((entry) => {
      const vec = entry.explodeMap[explodeMode];
      if (vec) {
        entry.group.position.copy(entry.basePos).addScaledVector(vec, val);
      } else {
        entry.group.position.copy(entry.basePos);
      }
      if (entry.guideLine) {
        const showGuide = Boolean(vec && val > 0.03 && isEntryEffectivelyVisible(entry));
        entry.guideLine.visible = showGuide;
        if (showGuide) {
          const p0 = entry.anchorWorld;
          const p1 = entry.anchorWorld.clone().addScaledVector(vec, val);
          entry.guideLine.geometry.setFromPoints([p0, p1]);
          entry.guideLine.computeLineDistances();
        }
      }
    });
  }

  function isEntryEffectivelyVisible(entry) {
    const lyr = layers[entry.meta.layer];
    return Boolean(lyr && lyr.visible && !entry.userHidden);
  }

  // ---------------------------------------------------------------------------
  // Selection, Highlighting & Compact Part Inspector Card
  // ---------------------------------------------------------------------------
  let selectedId = null;
  let highlightPulldown = false;
  let ghostJig = false;
  let activeLandmarkId = null;
  const LABEL_MODES = ["selected", "model", "all", "off"];
  let labelModeIdx = 0; // default: Selected

  function updateMaterials() {
    partRegistry.forEach((entry, id) => {
      const mat = entry.mesh.material;
      const isSel = id === selectedId;
      const isPull = highlightPulldown && entry.meta.pulldownFirst;

      if (isSel) {
        mat.emissive.setHex(0x38bdf8);
        mat.emissiveIntensity = 0.45;
      } else if (isPull) {
        mat.emissive.setHex(0xf59e0b);
        mat.emissiveIntensity = 0.55;
      } else {
        mat.emissive.setHex(0x000000);
        mat.emissiveIntensity = 0.0;
      }

      if (entry.meta.kind === "aid") {
        mat.transparent = ghostJig && !isSel && !isPull;
        mat.opacity = ghostJig && !isSel && !isPull ? 0.28 : 1.0;
        mat.depthWrite = !(ghostJig && !isSel && !isPull);
      }
      mat.needsUpdate = true;
    });
  }

  function selectPart(id, focusCamera) {
    selectedId = id;
    updateMaterials();

    document.querySelectorAll(".part-item").forEach((el) => {
      el.classList.toggle("selected", el.dataset.partId === id);
    });

    const card = document.getElementById("part-card");
    if (!id || !partRegistry.has(id)) {
      card.classList.add("hidden");
      return;
    }

    const entry = partRegistry.get(id);
    const m = entry.meta;
    const kindEl = document.getElementById("pc-kind");
    kindEl.textContent = m.kind === "aid" ? "TEMP AID · DO NOT IMPOUND" : "SUBMITTED MODEL";
    kindEl.className = "part-kind-pill " + m.kind;

    document.getElementById("pc-code").textContent = m.code;
    document.getElementById("pc-name").textContent = m.name;
    document.getElementById("pc-plate").textContent = m.plate || "—";
    document.getElementById("pc-mark").textContent =
      m.markMm != null ? `${m.markMm} mm (Res ${m.residue})` : m.residue ? `Res ${m.residue}` : "N/A";
    document.getElementById("pc-mat").textContent = m.material || "—";
    document.getElementById("pc-notes").textContent = m.notes || "";
    document.getElementById("pc-hide").textContent = entry.userHidden ? "Show Part" : "Hide Part";
    card.classList.remove("hidden");

    if (focusCamera) focusOnEntry(entry);
  }

  function focusOnEntry(entry) {
    const box = new THREE.Box3().setFromObject(entry.group);
    const pt = new THREE.Vector3();
    const sz = new THREE.Vector3();
    box.getCenter(pt);
    box.getSize(sz);
    const rad = Math.max(sz.length() * 0.55, 28);
    if (currentViewMode !== "persp") setViewMode("persp", false);
    const dir = new THREE.Vector3().subVectors(perspCam.position, controls.target).normalize();
    if (dir.lengthSq() < 0.01) dir.set(0.6, -0.7, 0.45).normalize();
    animateCameraTo(pt.clone().addScaledVector(dir, Math.min(Math.max(rad * 2.4, 75), 240)), pt);
  }

  function focusOnPoint(pt, dist) {
    if (currentViewMode !== "persp") setViewMode("persp", false);
    const dir = new THREE.Vector3().subVectors(perspCam.position, controls.target).normalize();
    if (dir.lengthSq() < 0.01) dir.set(0.55, -0.7, 0.45).normalize();
    animateCameraTo(pt.clone().addScaledVector(dir, dist || 120), pt);
  }

  // Smooth Camera Animation
  let camAnim = null;
  function animateCameraTo(newPos, newTarget) {
    camAnim = {
      startPos: activeCam.position.clone(),
      endPos: newPos.clone(),
      startTarget: controls.target.clone(),
      endTarget: newTarget.clone(),
      t: 0,
    };
  }

  // ---------------------------------------------------------------------------
  // Perspective & Exact Orthographic Views (Matching 1:1 Inspection Templates)
  // ---------------------------------------------------------------------------
  function setViewMode(mode, animate) {
    currentViewMode = mode;
    document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === mode));
    const hudCam = document.getElementById("hud-cam");

    if (mode === "persp") {
      activeCam = perspCam;
      perspCam.up.set(0, 0, 1);
      attachControls(perspCam, true);
      hudCam.textContent = "Perspective 3D";
      if (animate !== false) {
        animateCameraTo(new THREE.Vector3(center.x + 175, center.y - 245, center.z + 155), center);
      }
      return;
    }

    activeCam = orthoCam;
    orthoCam.zoom = 1.05;
    if (mode === "top") {
      orthoCam.up.set(0, 1, 0);
      orthoCam.position.set(center.x, center.y, center.z + 420);
      hudCam.textContent = "Ortho Top (XY) · Template P1";
    } else if (mode === "front") {
      orthoCam.up.set(0, 0, 1);
      orthoCam.position.set(center.x, center.y - 420, center.z);
      hudCam.textContent = "Ortho Front (XZ) · Template P2";
    } else if (mode === "side") {
      orthoCam.up.set(0, 0, 1);
      orthoCam.position.set(center.x + 420, center.y, center.z);
      hudCam.textContent = "Ortho Side (YZ) · Template P3";
    }
    orthoCam.lookAt(center);
    orthoCam.updateProjectionMatrix();
    attachControls(orthoCam, false); // keep true orthographic alignment (pan + zoom cleanly!)
    controls.target.copy(center);
    controls.update();
    camAnim = null;
  }

  function resizeViewport() {
    const w = viewportWrap.clientWidth || 800;
    const h = viewportWrap.clientHeight || 600;
    renderer.setSize(w, h, false);
    const aspect = w / h;
    perspCam.aspect = aspect;
    perspCam.updateProjectionMatrix();

    orthoCam.left = -orthoFrustum * aspect;
    orthoCam.right = orthoFrustum * aspect;
    orthoCam.top = orthoFrustum;
    orthoCam.bottom = -orthoFrustum;
    orthoCam.updateProjectionMatrix();
  }
  window.addEventListener("resize", resizeViewport);

  // ---------------------------------------------------------------------------
  // Raycasting (Click to Select, Distinguish Drag vs Click)
  // ---------------------------------------------------------------------------
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let downXY = null;

  canvas.addEventListener("pointerdown", (e) => {
    downXY = { x: e.clientX, y: e.clientY };
  });
  canvas.addEventListener("pointerup", (e) => {
    if (!downXY) return;
    const dist = Math.hypot(e.clientX - downXY.x, e.clientY - downXY.y);
    downXY = null;
    if (dist > 5) return; // ignore orbit/pan drags

    const rect = canvas.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, activeCam);

    const visiblePickables = pickables.filter((m) => {
      const entry = partRegistry.get(m.userData.partId);
      return entry && isEntryEffectivelyVisible(entry);
    });
    const hits = raycaster.intersectObjects(visiblePickables, false);
    if (hits.length > 0) {
      selectPart(hits[0].object.userData.partId, false);
    } else {
      selectPart(null, false);
    }
  });

  // ---------------------------------------------------------------------------
  // 3D Floating Callout Labels (Projected HTML)
  // ---------------------------------------------------------------------------
  const labelDomMap = new Map();
  function syncLabels() {
    const mode = LABEL_MODES[labelModeIdx];
    const w = viewportWrap.clientWidth;
    const h = viewportWrap.clientHeight;
    const proj = new THREE.Vector3();

    const activeIds = new Set();

    partRegistry.forEach((entry, id) => {
      if (id === "model_f01_backbone" && mode !== "selected") return;
      if (!isEntryEffectivelyVisible(entry)) return;
      const show =
        (mode === "all") ||
        (mode === "model" && entry.meta.kind === "model") ||
        (mode === "selected" && (id === selectedId || (highlightPulldown && entry.meta.pulldownFirst)));
      if (!show) return;

      const offset = entry.explodeMap[explodeMode]
        ? entry.explodeMap[explodeMode].clone().multiplyScalar(explodeFactor)
        : new THREE.Vector3();
      const basePt = entry.anchorWorld || new THREE.Vector3(entry.meta.labelPos[0], entry.meta.labelPos[1], entry.meta.labelPos[2]);
      proj.copy(basePt).add(offset).project(activeCam);
      if (proj.z > 1 || proj.x < -1.05 || proj.x > 1.05 || proj.y < -1.05 || proj.y > 1.05) return;

      const sx = (proj.x * 0.5 + 0.5) * w;
      const sy = (-proj.y * 0.5 + 0.5) * h;
      activeIds.add(id);

      let el = labelDomMap.get(id);
      if (!el) {
        el = document.createElement("div");
        el.textContent = entry.meta.code;
        el.addEventListener("click", (ev) => {
          ev.stopPropagation();
          selectPart(id, true);
        });
        labelsLayer.appendChild(el);
        labelDomMap.set(id, el);
      }
      el.className =
        "label-3d " +
        (highlightPulldown && entry.meta.pulldownFirst ? "pulldown" : entry.meta.kind) +
        (id === selectedId ? " selected" : "");
      el.style.left = `${sx}px`;
      el.style.top = `${sy}px`;
      el.style.display = "block";
    });

    // Landmark distance labels when Landmark overlay is active
    if (landmarksGroup.visible) {
      landmarkObjs.forEach(({ lm, mid }) => {
        if (!lm.primaryGauge && lm.id !== activeLandmarkId) return;
        proj.copy(mid).project(activeCam);
        if (proj.z > 1) return;
        const key = "lm_" + lm.id;
        activeIds.add(key);
        let el = labelDomMap.get(key);
        if (!el) {
          el = document.createElement("div");
          el.className = "label-3d landmark";
          labelsLayer.appendChild(el);
          labelDomMap.set(key, el);
        }
        el.textContent = `${lm.from}–${lm.to}: ${lm.targetMm} mm`;
        el.style.left = `${(proj.x * 0.5 + 0.5) * w}px`;
        el.style.top = `${(-proj.y * 0.5 + 0.5) * h}px`;
        el.style.display = "block";
      });
    }

    labelDomMap.forEach((el, k) => {
      if (!activeIds.has(k)) el.style.display = "none";
    });
  }

  // ---------------------------------------------------------------------------
  // Layer Presets & Interactive Controls
  // ---------------------------------------------------------------------------
  function setLayerState(map) {
    Object.entries(map).forEach(([k, v]) => {
      if (layers[k]) layers[k].visible = v;
      const cb = document.querySelector(`input[data-layer="${k}"]`);
      if (cb) cb.checked = v;
    });
    updateBanners();
    applyExplode(explodeFactor);
  }

  function updateBanners() {
    const anyAid = layers.jig_base.visible || layers.jig_lower.visible || layers.jig_upper.visible || layers.jig_mandrel.visible;
    document.getElementById("hud-impound-banner").style.display = anyAid ? "none" : "inline-block";
    document.getElementById("hud-extract-banner").style.display = highlightPulldown ? "inline-block" : "none";
  }

  function applyPreset(name) {
    document.querySelectorAll(".btn-preset").forEach((b) => b.classList.toggle("active", b.dataset.preset === name));
    highlightPulldown = false;
    document.getElementById("chk-pulldown").checked = false;

    if (name === "full") {
      setLayerState({
        backbone: true, model_endcaps: true, model_f05: true, model_f06: true, model_f07: true,
        jig_base: true, jig_lower: true, jig_upper: true, jig_mandrel: false,
      });
      targetExplodeFactor = 0;
    } else if (name === "model") {
      setLayerState({
        backbone: true, model_endcaps: true, model_f05: true, model_f06: true, model_f07: true,
        jig_base: false, jig_lower: false, jig_upper: false, jig_mandrel: false,
      });
      targetExplodeFactor = 0;
    } else if (name === "jig") {
      setLayerState({
        backbone: true, model_endcaps: false, model_f05: false, model_f06: false, model_f07: false,
        jig_base: true, jig_lower: true, jig_upper: true, jig_mandrel: false,
      });
      targetExplodeFactor = 0;
    } else if (name === "extract") {
      setLayerState({
        backbone: true, model_endcaps: false, model_f05: false, model_f06: false, model_f07: false,
        jig_base: true, jig_lower: true, jig_upper: true, jig_mandrel: false,
      });
      highlightPulldown = true;
      document.getElementById("chk-pulldown").checked = true;
      setExplodeMode("jig", 0.85);
    }
    updateMaterials();
    updateBanners();
  }

  function setExplodeMode(mode, autoVal) {
    explodeMode = mode;
    document.querySelectorAll("[data-explode]").forEach((c) => c.classList.toggle("active", c.dataset.explode === mode));
    if (autoVal !== undefined) targetExplodeFactor = autoVal;

    // Frame the chosen mechanical interface cleanly!
    if (mode === "f05") {
      setLayerState({ backbone: true, model_f05: true, jig_base: false, jig_lower: false, jig_upper: false });
      focusOnEntry(partRegistry.get("model_f05_sialic_acid"));
    } else if (mode === "f06") {
      setLayerState({ backbone: true, model_f06: true, jig_base: false, jig_lower: false, jig_upper: false });
      focusOnEntry(partRegistry.get("model_f06_cys205"));
    } else if (mode === "endcaps") {
      setLayerState({ backbone: true, model_endcaps: true, jig_base: false, jig_lower: false, jig_upper: false });
      const pN = partRegistry.get("model_f02_ncap").basePos;
      const pC = partRegistry.get("model_f03_ccap").basePos;
      focusOnPoint(new THREE.Vector3().addVectors(pN, pC).multiplyScalar(0.5), 110);
    } else if (mode === "f07") {
      setLayerState({ backbone: true, model_f07: true, jig_base: false, jig_lower: false, jig_upper: false });
      focusOnEntry(partRegistry.get("model_f07_190helix"));
    } else if (mode === "jig") {
      setLayerState({ backbone: true, jig_base: true, jig_lower: true, jig_upper: true });
      highlightPulldown = true;
      document.getElementById("chk-pulldown").checked = true;
      updateMaterials();
      updateBanners();
    }
  }

  // ---------------------------------------------------------------------------
  // Populate Searchable Printed Hardware List
  // ---------------------------------------------------------------------------
  const partsListEl = document.getElementById("parts-list");
  const orderedParts = [
    ...DATA.parts.filter((p) => p.kind === "model"),
    ...DATA.parts.filter((p) => p.kind === "aid"),
  ];
  document.getElementById("part-count").textContent = String(orderedParts.length);

  function renderPartsList(filterStr) {
    const q = (filterStr || "").trim().toLowerCase();
    partsListEl.innerHTML = "";
    orderedParts.forEach((p) => {
      const hay = `${p.code} ${p.name} ${p.plate} ${p.material} ${p.residue || ""}`.toLowerCase();
      if (q && !hay.includes(q)) return;
      const entry = partRegistry.get(p.id);
      const row = document.createElement("div");
      row.className = "part-item" + (p.id === selectedId ? " selected" : "") + (entry.userHidden ? " is-hidden" : "");
      row.dataset.partId = p.id;
      row.innerHTML = `
        <div class="part-item-left">
          <span class="dot" style="background:${p.colorHex}"></span>
          <span class="part-item-code ${p.kind}">${p.code}</span>
          <span class="part-item-title">${p.name}</span>
        </div>
        ${p.pulldownFirst ? '<span class="pull-badge">PULL 1ST</span>' : ""}
      `;
      row.addEventListener("click", () => {
        if (!layers[p.layer].visible) {
          layers[p.layer].visible = true;
          const cb = document.querySelector(`input[data-layer="${p.layer}"]`);
          if (cb) cb.checked = true;
          updateBanners();
        }
        selectPart(p.id, true);
      });
      partsListEl.appendChild(row);
    });
  }
  renderPartsList("");

  // ---------------------------------------------------------------------------
  // Populate Assembly Steps & Persistent localStorage Checklist
  // ---------------------------------------------------------------------------
  function loadChecklist() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch (_) {
      return {};
    }
  }
  function saveChecklist(state) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (_) {
      /* ignore private-mode storage errors */
    }
  }

  let checkState = loadChecklist();
  const allCheckIds = DATA.assemblySteps.flatMap((s) => s.checks.map((c) => c.id));

  function updateChecklistProgress() {
    const done = allCheckIds.filter((id) => Boolean(checkState[id])).length;
    const total = allCheckIds.length;
    document.getElementById("progress-text").textContent = `${done} / ${total}`;
    document.getElementById("chk-badge").textContent = `${done}/${total}`;
    document.getElementById("progress-fill").style.width = `${Math.round((done / total) * 100)}%`;
  }

  function runStepAction(action) {
    if (action === "backbone") {
      setLayerState({ backbone: true, model_endcaps: false, model_f05: false, model_f06: false, model_f07: false, jig_base: false, jig_lower: false, jig_upper: false, jig_mandrel: false });
      document.getElementById("chk-ticks").checked = true;
      ticksGroup.visible = true;
      targetExplodeFactor = 0;
    } else if (action === "mandrel") {
      setLayerState({ backbone: true, model_endcaps: false, model_f05: false, model_f06: false, model_f07: false, jig_base: false, jig_lower: false, jig_upper: false, jig_mandrel: true });
      selectPart("aid_helix_mandrel", true);
      targetExplodeFactor = 0;
    } else if (action === "stage1") {
      setLayerState({ backbone: true, model_endcaps: false, model_f05: false, model_f06: false, model_f07: false, jig_base: true, jig_lower: true, jig_upper: false, jig_mandrel: false });
      targetExplodeFactor = 0;
    } else if (action === "stage2") {
      applyPreset("jig");
    } else if (action === "extract") {
      applyPreset("extract");
    } else if (action === "attachments") {
      applyPreset("model");
      setExplodeMode("all", 0.55);
    }
  }

  function renderAssemblySteps() {
    const container = document.getElementById("assembly-steps");
    container.innerHTML = "";
    DATA.assemblySteps.forEach((st) => {
      const card = document.createElement("div");
      card.className = "step-card";
      card.innerHTML = `
        <div class="step-card-head">
          <span class="step-title">Step ${st.step}: ${st.title}</span>
          <button class="btn btn-sm" data-step-action="${st.action}">Show 3D</button>
        </div>
        <p class="step-summary">${st.summary}</p>
      `;
      st.checks.forEach((chk) => {
        const lbl = document.createElement("label");
        lbl.className = "check-item" + (checkState[chk.id] ? " done" : "");
        const inp = document.createElement("input");
        inp.type = "checkbox";
        inp.checked = Boolean(checkState[chk.id]);
        inp.addEventListener("change", () => {
          checkState[chk.id] = inp.checked;
          lbl.classList.toggle("done", inp.checked);
          saveChecklist(checkState);
          updateChecklistProgress();
        });
        const sp = document.createElement("span");
        sp.textContent = chk.text;
        lbl.appendChild(inp);
        lbl.appendChild(sp);
        card.appendChild(lbl);
      });
      card.querySelector("[data-step-action]").addEventListener("click", () => runStepAction(st.action));
      container.appendChild(card);
    });
    updateChecklistProgress();
  }
  renderAssemblySteps();

  // ---------------------------------------------------------------------------
  // Populate Inspection Reference Tables (Landmarks & 20 Stations)
  // ---------------------------------------------------------------------------
  const lmTbody = document.querySelector("#landmarks-table tbody");
  DATA.landmarks.forEach((lm, idx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="mono">${lm.from}–${lm.to}</td>
      <td class="mono"><strong>${lm.targetMm.toFixed(1)}</strong> mm</td>
      <td class="mono">±${lm.tolMm.toFixed(0)}</td>
      <td>${lm.primaryGauge ? '<span class="gauge-pill">GAUGE</span>' : ""}</td>
    `;
    tr.title = lm.notes;
    tr.addEventListener("click", () => {
      activeLandmarkId = lm.id;
      landmarksGroup.visible = true;
      document.getElementById("chk-landmarks").checked = true;
      lmTbody.querySelectorAll("tr").forEach((r) => r.classList.remove("active-row"));
      tr.classList.add("active-row");
      landmarkObjs.forEach((o) => {
        const isAct = o.lm.id === lm.id;
        o.line.material.color.setHex(isAct ? 0xfacc15 : o.lm.primaryGauge ? 0x38bdf8 : 0x64748b);
        o.line.material.opacity = isAct ? 1.0 : 0.45;
      });
      focusOnPoint(landmarkObjs[idx].mid, 145);
    });
    lmTbody.appendChild(tr);
  });

  const stTbody = document.querySelector("#stations-table tbody");
  DATA.stations.forEach((st) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="mono"><strong>${st.tower}</strong>${st.pulldownFirst ? ' <span class="pull-badge">PULL</span>' : ""}</td>
      <td class="mono">${st.resName} ${st.residue}</td>
      <td class="mono">${st.markMm} mm</td>
      <td>${st.stage.startsWith("Stage 1") ? "S1 Low" : "S2 Up"}</td>
    `;
    tr.addEventListener("click", () => {
      const pid = `aid_tower_${st.tower}`;
      if (!layers[partRegistry.get(pid).meta.layer].visible) {
        layers[partRegistry.get(pid).meta.layer].visible = true;
        const cb = document.querySelector(`input[data-layer="${partRegistry.get(pid).meta.layer}"]`);
        if (cb) cb.checked = true;
      }
      selectPart(pid, true);
    });
    stTbody.appendChild(tr);
  });

  // ---------------------------------------------------------------------------
  // Wire UI Events & Keyboard Shortcuts
  // ---------------------------------------------------------------------------
  document.querySelectorAll("[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => setViewMode(btn.dataset.view, true));
  });
  document.getElementById("btn-fit").addEventListener("click", () => setViewMode(currentViewMode, true));

  document.querySelectorAll(".btn-preset").forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });

  document.querySelectorAll("input[data-layer]").forEach((cb) => {
    cb.addEventListener("change", () => {
      layers[cb.dataset.layer].visible = cb.checked;
      updateBanners();
      applyExplode(explodeFactor);
    });
  });

  document.getElementById("chk-ghost-jig").addEventListener("change", (e) => {
    ghostJig = e.target.checked;
    updateMaterials();
  });
  document.getElementById("chk-pulldown").addEventListener("change", (e) => {
    highlightPulldown = e.target.checked;
    updateMaterials();
    updateBanners();
  });
  document.getElementById("chk-ticks").addEventListener("change", (e) => {
    ticksGroup.visible = e.target.checked;
  });
  document.getElementById("chk-landmarks").addEventListener("change", (e) => {
    landmarksGroup.visible = e.target.checked;
  });
  document.getElementById("btn-toggle-lm-lines").addEventListener("click", () => {
    landmarksGroup.visible = !landmarksGroup.visible;
    document.getElementById("chk-landmarks").checked = landmarksGroup.visible;
  });
  document.getElementById("chk-grid").addEventListener("change", (e) => {
    gridHelper.visible = e.target.checked;
    axesHelper.visible = e.target.checked;
  });

  document.getElementById("btn-labels").addEventListener("click", () => {
    labelModeIdx = (labelModeIdx + 1) % LABEL_MODES.length;
    const names = { selected: "Selected", model: "Model", all: "All", off: "Off" };
    document.getElementById("btn-labels").textContent = `Labels: ${names[LABEL_MODES[labelModeIdx]]}`;
  });

  document.getElementById("btn-sidebar").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("collapsed");
    resizeViewport();
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === "pane-" + tab.dataset.tab));
    });
  });

  document.getElementById("part-search").addEventListener("input", (e) => renderPartsList(e.target.value));
  document.getElementById("btn-show-all-parts").addEventListener("click", () => {
    partRegistry.forEach((entry) => {
      entry.userHidden = false;
      entry.group.visible = true;
    });
    renderPartsList(document.getElementById("part-search").value);
    if (selectedId) selectPart(selectedId, false);
  });

  document.getElementById("pc-close").addEventListener("click", () => selectPart(null, false));
  document.getElementById("pc-focus").addEventListener("click", () => {
    if (selectedId && partRegistry.has(selectedId)) focusOnEntry(partRegistry.get(selectedId));
  });
  document.getElementById("pc-hide").addEventListener("click", () => {
    if (!selectedId || !partRegistry.has(selectedId)) return;
    const entry = partRegistry.get(selectedId);
    entry.userHidden = !entry.userHidden;
    entry.group.visible = !entry.userHidden;
    document.getElementById("pc-hide").textContent = entry.userHidden ? "Show Part" : "Hide Part";
    renderPartsList(document.getElementById("part-search").value);
  });
  document.getElementById("pc-solo").addEventListener("click", () => {
    if (!selectedId || !partRegistry.has(selectedId)) return;
    const sel = partRegistry.get(selectedId);
    layers[sel.meta.layer].visible = true;
    const cb = document.querySelector(`input[data-layer="${sel.meta.layer}"]`);
    if (cb) cb.checked = true;
    partRegistry.forEach((entry, id) => {
      const keep = id === selectedId || id === "model_f01_backbone";
      entry.userHidden = !keep;
      entry.group.visible = keep;
    });
    updateBanners();
    renderPartsList(document.getElementById("part-search").value);
  });

  document.querySelectorAll("[data-explode]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const mode = chip.dataset.explode;
      setExplodeMode(mode, mode === "all" ? (explodeFactor > 0.05 ? explodeFactor : 0.75) : 0.85);
    });
  });

  const explodeSlider = document.getElementById("explode-slider");
  explodeSlider.addEventListener("input", (e) => {
    const v = Number(e.target.value) / 100.0;
    targetExplodeFactor = v;
    applyExplode(v);
  });
  document.getElementById("btn-explode-toggle").addEventListener("click", () => {
    targetExplodeFactor = targetExplodeFactor > 0.1 ? 0.0 : 1.0;
  });

  document.getElementById("btn-reset-checklist").addEventListener("click", () => {
    checkState = {};
    saveChecklist(checkState);
    renderAssemblySteps();
  });

  window.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (e.key === "1") setViewMode("persp", true);
    else if (e.key === "2") setViewMode("top", true);
    else if (e.key === "3") setViewMode("front", true);
    else if (e.key === "4") setViewMode("side", true);
    else if (e.key === "r" || e.key === "R") setViewMode(currentViewMode, true);
    else if (e.key === "e" || e.key === "E") targetExplodeFactor = targetExplodeFactor > 0.1 ? 0.0 : 1.0;
    else if (e.key === "l" || e.key === "L") document.getElementById("btn-labels").click();
    else if (e.key === "Escape") selectPart(null, false);
  });

  // ---------------------------------------------------------------------------
  // Boot & Render Loop
  // ---------------------------------------------------------------------------
  resizeViewport();
  setViewMode("persp", false);
  perspCam.position.set(center.x + 175, center.y - 245, center.z + 155);
  controls.target.copy(center);
  controls.update();

  function animate() {
    requestAnimationFrame(animate);

    if (Math.abs(targetExplodeFactor - explodeFactor) > 0.002) {
      applyExplode(explodeFactor + (targetExplodeFactor - explodeFactor) * 0.16);
    } else if (targetExplodeFactor !== explodeFactor) {
      applyExplode(targetExplodeFactor);
    }

    if (camAnim) {
      camAnim.t = Math.min(1, camAnim.t + 0.08);
      const ease = 1 - Math.pow(1 - camAnim.t, 3);
      activeCam.position.lerpVectors(camAnim.startPos, camAnim.endPos, ease);
      controls.target.lerpVectors(camAnim.startTarget, camAnim.endTarget, ease);
      if (camAnim.t >= 1) camAnim = null;
    }

    controls.update();
    renderer.render(scene, activeCam);
    syncLabels();
  }
  animate();
})();
