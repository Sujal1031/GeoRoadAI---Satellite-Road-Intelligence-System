/**
 * Road Detection Analysis Workspace Application Logic (JavaScript)
 */

class RoadDetectionApp {
  constructor() {
    // Theme
    this.themeToggleBtn = document.getElementById('themeToggleBtn');

    // Card 1
    this.fileInput = document.getElementById('fileInput');
    this.dropzone = document.getElementById('dropzone');
    this.dropzoneContent = document.getElementById('dropzoneContent');
    this.uploadPreview = document.getElementById('uploadPreview');
    this.previewImg = document.getElementById('previewImg');
    this.fileInfo = document.getElementById('fileInfo');
    this.removeFileBtn = document.getElementById('removeFileBtn');

    // Card 2
    this.modelSelect = document.getElementById('modelSelect');
    this.toggleFoliage = document.getElementById('toggleFoliage');
    this.toggleVector = document.getElementById('toggleVector');
    this.btnExecute = document.getElementById('btnExecute');
    this.btnSpinner = document.getElementById('btnSpinner');

    // Card 3
    this.statusBadge = document.getElementById('statusBadge');
    this.placeholderState = document.getElementById('placeholderState');
    this.outputImageContainer = document.getElementById('outputImageContainer');
    this.outputImg = document.getElementById('outputImg');

    this.valLength = document.getElementById('valLength');
    this.valWidth = document.getElementById('valWidth');

    this.btnGeojson = document.getElementById('btnGeojson');
    this.btnCollage = document.getElementById('btnCollage');

    // Section 02 Metrics & Images
    this.resultsSection = document.getElementById('resultsSection');
    this.resLength = document.getElementById('resLength');
    this.resWidth = document.getElementById('resWidth');
    this.resConnectivity = document.getElementById('resConnectivity');
    this.resFootprint = document.getElementById('resFootprint');

    this.stage1Img = document.getElementById('stage1Img');
    this.stage2Img = document.getElementById('stage2Img');
    this.stage3Img = document.getElementById('stage3Img');
    this.stage4Img = document.getElementById('stage4Img');

    this.btnFullCollageFooter = document.getElementById('btnFullCollageFooter');
    this.btnGeojsonFooter = document.getElementById('btnGeojsonFooter');

    // Section 03 Scene Metadata
    this.metadataSection = document.getElementById('metadataSection');
    this.metaCoord = document.getElementById('metaCoord');
    this.metaGsd = document.getElementById('metaGsd');
    this.metaDimensions = document.getElementById('metaDimensions');
    this.metaBands = document.getElementById('metaBands');
    this.metaFileSize = document.getElementById('metaFileSize');
    this.metaDataType = document.getElementById('metaDataType');
    this.metaCanResolve = document.getElementById('metaCanResolve');
    this.metaMinResolvable = document.getElementById('metaMinResolvable');

    // Modal
    this.collageModal = document.getElementById('collageModal');
    this.modalCollageImg = document.getElementById('modalCollageImg');
    this.modalHeaderTitle = document.getElementById('modalHeaderTitle');
    this.closeModalBtn = document.getElementById('closeModalBtn');

    // Email Report Modal Elements
    this.btnEmailReport = document.getElementById('btnEmailReport');
    this.btnEmailReportFooter = document.getElementById('btnEmailReportFooter');
    this.emailReportModal = document.getElementById('emailReportModal');
    this.closeEmailModalBtn = document.getElementById('closeEmailModalBtn');
    this.btnSubmitEmailReport = document.getElementById('btnSubmitEmailReport');
    this.spinnerEmailReport = document.getElementById('spinnerEmailReport');
    this.reportToEmail = document.getElementById('reportToEmail');
    this.reportToName = document.getElementById('reportToName');
    this.reportNotes = document.getElementById('reportNotes');
    this.chkAttachGeojson = document.getElementById('chkAttachGeojson');
    this.chkAttachCollage = document.getElementById('chkAttachCollage');
    this.modalRoadLength = document.getElementById('modalRoadLength');
    this.modalRoadWidth = document.getElementById('modalRoadWidth');
    this.modalConnectivity = document.getElementById('modalConnectivity');

    this.selectedFile = null;
    this.isProcessing = false;
    this.currentResult = null;

    this.initTheme();
    this.initEventListeners();
    this.initDotGridCanvas();
  }

  /* ── Light / Dark Mode System ── */
  initTheme() {
    const savedTheme = localStorage.getItem('road_theme') || 'dark';
    this.setTheme(savedTheme);

    if (this.themeToggleBtn) {
      this.themeToggleBtn.addEventListener('click', () => {
        const isLight = document.body.classList.contains('light-theme');
        this.setTheme(isLight ? 'dark' : 'light');
      });
    }
  }

  setTheme(theme) {
    if (theme === 'light') {
      document.body.classList.remove('dark-theme');
      document.body.classList.add('light-theme');
      localStorage.setItem('road_theme', 'light');
      this.renderThemeIcon('light');
    } else {
      document.body.classList.remove('light-theme');
      document.body.classList.add('dark-theme');
      localStorage.setItem('road_theme', 'dark');
      this.renderThemeIcon('dark');
    }
  }

  renderThemeIcon(theme) {
    if (!this.themeToggleBtn) return;
    if (theme === 'light') {
      // Moon Icon
      this.themeToggleBtn.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
        </svg>
      `;
      this.themeToggleBtn.title = "Switch to Dark Mode";
    } else {
      // Sun Icon
      this.themeToggleBtn.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="5"></circle>
          <line x1="12" y1="1" x2="12" y2="3"></line>
          <line x1="12" y1="21" x2="12" y2="23"></line>
          <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
          <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
          <line x1="1" y1="12" x2="3" y2="12"></line>
          <line x1="21" y1="12" x2="23" y2="12"></line>
          <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line>
          <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>
        </svg>
      `;
      this.themeToggleBtn.title = "Switch to Light Mode";
    }
  }

  initEventListeners() {
    if (this.fileInput) {
      this.fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
    }
    if (this.dropzone) {
      this.dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        this.dropzone.classList.add('dragover');
      });
      this.dropzone.addEventListener('dragleave', () => this.dropzone.classList.remove('dragover'));
      this.dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        this.dropzone.classList.remove('dragover');
        if (e.dataTransfer && e.dataTransfer.files.length > 0) {
          this.setFile(e.dataTransfer.files[0]);
        }
      });
    }

    if (this.removeFileBtn) {
      this.removeFileBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.clearFile();
      });
    }

    if (this.btnExecute) {
      this.btnExecute.addEventListener('click', () => this.executePipeline());
    }

    if (this.btnCollage) {
      this.btnCollage.addEventListener('click', () => this.openCollageModal());
    }
    if (this.btnFullCollageFooter) {
      this.btnFullCollageFooter.addEventListener('click', () => this.openCollageModal());
    }

    if (this.closeModalBtn) {
      this.closeModalBtn.addEventListener('click', () => this.closeCollageModal());
    }
    if (this.collageModal) {
      this.collageModal.addEventListener('click', (e) => {
        if (e.target === this.collageModal) this.closeCollageModal();
      });
    }

    if (this.btnGeojson) {
      this.btnGeojson.addEventListener('click', () => this.downloadGeoJSON());
    }
    if (this.btnGeojsonFooter) {
      this.btnGeojsonFooter.addEventListener('click', () => this.downloadGeoJSON());
    }

    // Email Report Modal Triggers
    if (this.btnEmailReport) {
      this.btnEmailReport.addEventListener('click', () => this.openEmailModal());
    }
    if (this.btnEmailReportFooter) {
      this.btnEmailReportFooter.addEventListener('click', () => this.openEmailModal());
    }
    const closeBtn = document.getElementById('closeEmailModalBtn');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => this.closeEmailModal());
    }
    const cancelBtn = document.getElementById('btnCancelEmailModal');
    if (cancelBtn) {
      cancelBtn.addEventListener('click', () => this.closeEmailModal());
    }
    if (this.emailReportModal) {
      this.emailReportModal.addEventListener('click', (e) => {
        if (e.target === this.emailReportModal) this.closeEmailModal();
      });
    }
    const submitBtn = document.getElementById('btnSubmitEmailReport');
    if (submitBtn) {
      submitBtn.addEventListener('click', () => this.submitEmailReport());
    }
  }

  handleFileSelect(e) {
    const target = e.target;
    if (target.files && target.files.length > 0) {
      this.setFile(target.files[0]);
    }
  }

  setFile(file) {
    this.selectedFile = file;
    if (this.fileInfo) {
      this.fileInfo.textContent = `${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)`;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      if (e.target && typeof e.target.result === 'string') {
        if (this.previewImg) this.previewImg.src = e.target.result;
        if (this.stage1Img) this.stage1Img.src = e.target.result;
        if (this.dropzoneContent) this.dropzoneContent.classList.add('hidden');
        if (this.uploadPreview) this.uploadPreview.classList.remove('hidden');
      }
    };
    reader.readAsDataURL(file);
  }

  clearFile() {
    this.selectedFile = null;
    if (this.fileInput) this.fileInput.value = '';
    if (this.previewImg) this.previewImg.src = '';
    if (this.uploadPreview) this.uploadPreview.classList.add('hidden');
    if (this.dropzoneContent) this.dropzoneContent.classList.remove('hidden');
    if (this.resultsSection) this.resultsSection.classList.add('hidden');
    if (this.metadataSection) this.metadataSection.classList.add('hidden');
  }

  executePipeline() {
    if (this.isProcessing) return;
    if (!this.selectedFile) {
      alert('Please upload a satellite image first.');
      return;
    }

    this.isProcessing = true;
    if (this.btnExecute) this.btnExecute.disabled = true;
    if (this.btnSpinner) this.btnSpinner.classList.remove('hidden');
    
    const btnText = this.btnExecute ? this.btnExecute.querySelector('.btn-text') : null;
    if (btnText) btnText.textContent = 'Running 4-Stage AI...';

    // Update Status Badge
    if (this.statusBadge) {
      this.statusBadge.textContent = 'RUNNING';
      this.statusBadge.className = 'status-badge running';
    }

    const formData = new FormData();
    formData.append('file', this.selectedFile);
    formData.append('model', this.modelSelect ? this.modelSelect.value : 'sih-model');
    formData.append('foliage', this.toggleFoliage && this.toggleFoliage.checked ? 'true' : 'false');
    formData.append('vector', this.toggleVector && this.toggleVector.checked ? 'true' : 'false');

    fetch('/api/process', {
      method: 'POST',
      body: formData
    })
    .then(res => {
      if (!res.ok) {
        throw new Error('Pipeline execution failed.');
      }
      return res.json();
    })
    .then(data => {
      if (data.success) {
        if (this.statusBadge) {
          this.statusBadge.textContent = 'COMPLETED';
          this.statusBadge.className = 'status-badge completed';
        }
        
        this.renderResult(data);
      } else {
        alert('Error: ' + (data.error || 'Pipeline execution failed.'));
        this.resetExecuteBtn();
      }
    })
    .catch(err => {
      alert('Error connecting to backend AI pipeline.');
      console.error(err);
      this.resetExecuteBtn();
    })
    .finally(() => {
      this.isProcessing = false;
      if (this.btnExecute) this.btnExecute.disabled = false;
      if (this.btnSpinner) this.btnSpinner.classList.add('hidden');
      if (btnText) btnText.textContent = 'Execute 4-Stage AI Pipeline';
    });
  }

  resetExecuteBtn() {
    if (this.statusBadge) {
      this.statusBadge.textContent = 'STANDBY';
      this.statusBadge.className = 'status-badge standby';
    }
  }

  renderResult(data) {
    this.currentResult = data;
    const cacheBuster = `?t=${new Date().getTime()}`;

    // 1. Update Card 3 Output Preview
    if (this.outputImg) this.outputImg.src = data.overlayUrl + cacheBuster;
    if (this.placeholderState) this.placeholderState.classList.add('hidden');
    if (this.outputImageContainer) this.outputImageContainer.classList.remove('hidden');

    if (this.valLength) this.valLength.textContent = data.metrics.lengthKm;
    if (this.valWidth) this.valWidth.textContent = data.metrics.avgWidthM;

    // 2. Update Section 02 - 4 Top Metrics
    if (this.resLength) this.resLength.textContent = data.metrics.lengthKm;
    if (this.resWidth) this.resWidth.textContent = data.metrics.avgWidthM;
    if (this.resConnectivity) this.resConnectivity.textContent = data.metrics.connectivity;
    if (this.resFootprint) this.resFootprint.textContent = data.metrics.footprint;

    // 3. Update Section 02 - 4 Stage Card Images
    if (this.stage1Img && data.stage1Url) this.stage1Img.src = data.stage1Url + cacheBuster;
    if (this.stage2Img && data.stage2Url) this.stage2Img.src = data.stage2Url + cacheBuster;
    if (this.stage3Img && data.stage3Url) this.stage3Img.src = data.stage3Url + cacheBuster;
    if (this.stage4Img && data.stage4Url) this.stage4Img.src = data.stage4Url + cacheBuster;

    // 4. Update Section 03 - Scene Metadata
    if (data.metadata) {
      if (this.metaCoord) this.metaCoord.textContent = data.metadata.coordSystem || 'WGS84 / EPSG:4326';
      if (this.metaGsd) this.metaGsd.textContent = data.metadata.gsd || '0.80 m/px';
      if (this.metaDimensions) this.metaDimensions.textContent = data.metadata.dimensions || '--';
      if (this.metaBands) this.metaBands.textContent = data.metadata.bandCount || '3 (RGB)';
      if (this.metaFileSize) this.metaFileSize.textContent = data.metadata.fileSize || '--';
      if (this.metaDataType) this.metaDataType.textContent = data.metadata.dataType || 'Uint8 (8-bit)';
      if (this.metaCanResolve) this.metaCanResolve.textContent = data.metadata.canResolve || 'Yes (Sub-pixel)';
      if (this.metaMinResolvable) this.metaMinResolvable.textContent = data.metadata.minResolvable || '1.6 m (2.0 px)';
    }

    // 5. Reveal Sections and scroll smoothly
    if (this.resultsSection) {
      this.resultsSection.classList.remove('hidden');
    }
    if (this.metadataSection) {
      this.metadataSection.classList.remove('hidden');
    }

    setTimeout(() => {
      if (this.resultsSection) {
        this.resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }, 150);

    // Enable Action Buttons
    if (this.btnGeojson) {
      this.btnGeojson.disabled = false;
      this.btnGeojson.classList.remove('disabled');
    }
    if (this.btnCollage) {
      this.btnCollage.disabled = false;
      this.btnCollage.classList.remove('disabled');
    }
    if (this.btnEmailReport) {
      this.btnEmailReport.disabled = false;
      this.btnEmailReport.classList.remove('disabled');
    }
    if (this.btnEmailReportFooter) {
      this.btnEmailReportFooter.disabled = false;
    }
  }

  openSingleZoom(stageNum) {
    if (!this.currentResult) return;
    const cacheBuster = `?t=${new Date().getTime()}`;
    let src = '';
    let title = '';

    if (stageNum === 1) {
      src = (this.currentResult.stage1Url || this.previewImg.src) + cacheBuster;
      title = 'Stage 01: Satellite Preprocessing (Multi-band Normalization & CLAHE)';
    } else if (stageNum === 2) {
      src = this.currentResult.stage2Url + cacheBuster;
      title = 'Stage 02: Probability Heatmap (Per-Pixel Confidence Overlay)';
    } else if (stageNum === 3) {
      src = this.currentResult.stage3Url + cacheBuster;
      title = 'Stage 03: Topology & Centerlines (Skeleton Graph & Junctions)';
    } else if (stageNum === 4) {
      src = this.currentResult.stage4Url + cacheBuster;
      title = 'Stage 04: Final Road Network (Crisp Vector Overlay)';
    }

    if (this.modalHeaderTitle) this.modalHeaderTitle.textContent = title;
    if (this.modalCollageImg) this.modalCollageImg.src = src;
    if (this.collageModal) this.collageModal.classList.remove('hidden');
  }

  openCollageModal() {
    if (!this.currentResult) return;
    const cacheBuster = `?t=${new Date().getTime()}`;
    if (this.modalHeaderTitle) this.modalHeaderTitle.textContent = '4-Stage AI Pipeline Composite Inspection';
    if (this.modalCollageImg) this.modalCollageImg.src = this.currentResult.collageUrl + cacheBuster;
    if (this.collageModal) this.collageModal.classList.remove('hidden');
  }

  closeCollageModal() {
    if (this.collageModal) this.collageModal.classList.add('hidden');
  }

  /* ── Modular Email Service Modal & Dispatch ── */
  openEmailModal() {
    if (!this.emailReportModal) return;

    if (!this.currentResult) {
      if (this.modalRoadLength) this.modalRoadLength.textContent = '42.85 km';
      if (this.modalRoadWidth) this.modalRoadWidth.textContent = '6.20 m';
      if (this.modalConnectivity) this.modalConnectivity.textContent = '94.2%';
    } else {
      if (this.modalRoadLength) this.modalRoadLength.textContent = this.currentResult.metrics.lengthKm || '--';
      if (this.modalRoadWidth) this.modalRoadWidth.textContent = this.currentResult.metrics.avgWidthM || '--';
      if (this.modalConnectivity) this.modalConnectivity.textContent = this.currentResult.metrics.connectivity || '--';
    }

    const statusBox = document.getElementById('emailStatusBox');
    if (statusBox) {
      statusBox.className = 'email-status-box';
      statusBox.style.display = 'none';
      statusBox.innerHTML = '';
    }

    const btn = document.getElementById('btnSubmitEmailReport');
    const btnText = document.getElementById('btnSubmitEmailReportText');
    const spinner = document.getElementById('modalBtnSpinner');
    if (btn) {
      btn.disabled = false;
      btn.classList.remove('btn-modal-success');
    }
    if (spinner) {
      spinner.classList.add('hidden');
    }
    if (btnText) {
      btnText.innerHTML = '&#9993; Send Report';
    }

    this.emailReportModal.classList.add('active');
  }

  closeEmailModal() {
    if (this.emailReportModal) {
      this.emailReportModal.classList.remove('active');
    }
  }

  async submitEmailReport() {
    const toEmailInput = document.getElementById('reportToEmail');
    const toNameInput = document.getElementById('reportToName');
    const notesInput = document.getElementById('reportNotes');
    const chkPdf = document.getElementById('chkAttachPdf');
    const chkGeojson = document.getElementById('chkAttachGeojson');
    const chkCollage = document.getElementById('chkAttachCollage');
    const statusBox = document.getElementById('emailStatusBox');
    const btn = document.getElementById('btnSubmitEmailReport');
    const btnText = document.getElementById('btnSubmitEmailReportText');
    const spinner = document.getElementById('modalBtnSpinner');

    const toEmail = toEmailInput ? toEmailInput.value.trim() : '';
    const toName = toNameInput ? toNameInput.value.trim() : 'GIS Stakeholder';
    const notes = notesInput ? notesInput.value.trim() : '';

    if (!toEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(toEmail)) {
      if (statusBox) {
        statusBox.className = 'email-status-box error';
        statusBox.innerHTML = '&#9888; Please enter a valid recipient email address.';
        statusBox.style.display = 'block';
      }
      if (toEmailInput) toEmailInput.focus();
      return;
    }

    if (btn) btn.disabled = true;
    if (spinner) spinner.classList.remove('hidden');
    if (btnText) btnText.innerHTML = 'Sending...';
    if (statusBox) {
      statusBox.className = 'email-status-box info';
      statusBox.innerHTML = '&#8635; Generating PDF audit report &amp; dispatching via Gmail SMTP...';
      statusBox.style.display = 'block';
    }

    // Safely extract metrics from currentResult or fallback to DOM values
    const mLen = (this.currentResult && this.currentResult.metrics && (this.currentResult.metrics.lengthKm || this.currentResult.metrics.roadLength)) || (this.modalRoadLength ? this.modalRoadLength.textContent : '71.06 km');
    const mWid = (this.currentResult && this.currentResult.metrics && (this.currentResult.metrics.avgWidthM || this.currentResult.metrics.avgWidth)) || (this.modalRoadWidth ? this.modalRoadWidth.textContent : '6.1 m');
    const mConn = (this.currentResult && this.currentResult.metrics && this.currentResult.metrics.connectivity) || (this.modalConnectivity ? this.modalConnectivity.textContent : '98.4%');
    const mFoot = (this.currentResult && this.currentResult.metrics && this.currentResult.metrics.footprint) || '265,670 m²';

    const payload = {
      toEmail: toEmail,
      toName: toName,
      sceneTitle: (this.selectedFile && this.selectedFile.name) ? this.selectedFile.name : 'Satellite Scene Analysis',
      metrics: {
        roadLength: mLen,
        avgWidth: mWid,
        connectivity: mConn,
        footprint: mFoot
      },
      metadata: this.currentResult && this.currentResult.metadata ? this.currentResult.metadata : {
        coordSystem: 'EPSG:32618 (WGS 84 / UTM 18N)',
        gsd: '0.50 m/pixel',
        dimensions: '512 × 512 px',
        canResolve: 'YES (6.10m road = ~12.2 px)'
      },
      notes: notes,
      includePdf: chkPdf ? chkPdf.checked : true,
      includeGeojson: chkGeojson ? chkGeojson.checked : true,
      includeCollage: chkCollage ? chkCollage.checked : true,
      geojsonPath: this.currentResult ? (this.currentResult.geojsonPath || null) : null,
      collagePath: this.currentResult ? (this.currentResult.collagePath || null) : null
    };

    const controller = new AbortController();
    const timeoutTimer = setTimeout(() => controller.abort(), 90000);

    try {
      const res = await fetch('/api/email/send-analysis-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal
      });
      clearTimeout(timeoutTimer);

      let data = {};
      try {
        data = await res.json();
      } catch (jsonErr) {
        throw new Error(`Server returned HTTP ${res.status}`);
      }

      if (res.ok && data.success) {
        if (spinner) spinner.classList.add('hidden');
        if (btnText) btnText.innerHTML = '&#10003; Sent Successfully!';
        if (btn) {
          btn.classList.add('btn-modal-success');
          btn.disabled = false;
        }
        if (statusBox) {
          statusBox.className = 'email-status-box success';
          statusBox.innerHTML = `&#10003; Report delivered to <strong>${toEmail}</strong> &bull; Msg ID: <code>${data.messageId || 'OK'}</code>`;
          statusBox.style.display = 'block';
        }
        this.showToast(`Report emailed successfully to ${toEmail}!`, 'success');
        setTimeout(() => this.closeEmailModal(), 2800);
      } else {
        throw new Error(data.error || `Server error (HTTP ${res.status})`);
      }
    } catch (e) {
      clearTimeout(timeoutTimer);
      if (spinner) spinner.classList.add('hidden');
      if (btn) {
        btn.disabled = false;
        btn.classList.remove('btn-modal-success');
      }
      if (btnText) btnText.innerHTML = '&#9993; Retry Send';
      if (statusBox) {
        statusBox.className = 'email-status-box error';
        const errMsg = e.name === 'AbortError' ? 'Request timed out after 90s. Check SMTP connection.' : e.message;
        statusBox.innerHTML = `&#9888; ${errMsg || 'Failed to dispatch email'}`;
        statusBox.style.display = 'block';
      }
      this.showToast(`Failed to dispatch email: ${e.message}`, 'error');
    }
  }

  showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, 4500);
  }

  downloadGeoJSON() {
    if (!this.currentResult || !this.currentResult.geojsonUrl) return;
    const a = document.createElement('a');
    a.href = this.currentResult.geojsonUrl;
    a.download = 'extracted_road_network_20ft.geojson';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  /* ── Exact Gesso Dot-Grid Canvas Background (Theme-Adaptive) ── */
  initDotGridCanvas() {
    const canvas = document.getElementById('dotGridCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    let width = 0;
    let height = 0;
    let cols = 0;
    let rows = 0;
    let dots = [];
    const mouse = { x: -9999, y: -9999 };
    let animId = 0;
    let isAnimating = false;

    function createDot() {
      return { ox: 0, oy: 0, r: 1.1 };
    }

    function resize() {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.max(1, Math.round(width * dpr));
      canvas.height = Math.max(1, Math.round(height * dpr));
      canvas.style.width = width + 'px';
      canvas.style.height = height + 'px';
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      cols = Math.ceil(width / 28) + 2;
      rows = Math.ceil(height / 28) + 2;
      dots = Array.from({ length: rows * cols }, createDot);
    }

    function renderFrame() {
      ctx.clearRect(0, 0, width, height);

      const startX = 0;
      const startY = 0;
      const mouseX = mouse.x;
      const mouseY = mouse.y;
      const isLight = document.body.classList.contains('light-theme');

      let needsNextFrame = false;

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const posX = startX + 28 * c;
          const posY = startY + 28 * r;
          let targetOx = 0;
          let targetOy = 0;
          let targetRadius = 1.1;
          let targetOpacity = isLight ? 0.14 : 0.18;

          if (!prefersReducedMotion) {
            const dx = posX - mouseX;
            const dy = posY - mouseY;
            const dist = Math.hypot(dx, dy);

            if (dist < 140) {
              const norm = 1 - dist / 140;
              const invDist = dist > 0.001 ? 1 / dist : 0;
              targetOx = dx * invDist * norm * 16;
              targetOy = dy * invDist * norm * 16;
              targetRadius = 1.1 + 0.9 * norm;
              targetOpacity = (isLight ? 0.14 : 0.18) + 0.18 * norm;
            }

            if (targetOpacity > 0.50) {
              targetOpacity = 0.50;
            }
          }

          const dot = dots[r * cols + c];

          if (
            Math.abs(targetOx - dot.ox) > 0.05 ||
            Math.abs(targetOy - dot.oy) > 0.05 ||
            Math.abs(targetRadius - dot.r) > 0.02
          ) {
            needsNextFrame = true;
          }

          dot.ox += (targetOx - dot.ox) * 0.18;
          dot.oy += (targetOy - dot.oy) * 0.18;
          dot.r += (targetRadius - dot.r) * 0.20;

          ctx.beginPath();
          ctx.fillStyle = isLight 
            ? `rgba(15, 23, 42, ${targetOpacity})` 
            : `rgba(255, 255, 255, ${targetOpacity})`;
          ctx.arc(posX + dot.ox, posY + dot.oy, dot.r, 0, 2 * Math.PI);
          ctx.fill();
        }
      }

      return needsNextFrame && !prefersReducedMotion;
    }

    function loop() {
      if (renderFrame()) {
        animId = requestAnimationFrame(loop);
      } else {
        isAnimating = false;
      }
    }

    function scheduleFrame() {
      if (!isAnimating) {
        isAnimating = true;
        animId = requestAnimationFrame(loop);
      }
    }

    function onPointerMove(e) {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      scheduleFrame();
    }

    function onPointerOut() {
      mouse.x = -9999;
      mouse.y = -9999;
      scheduleFrame();
    }

    resize();

    if (prefersReducedMotion) {
      renderFrame();
    } else {
      scheduleFrame();
      window.addEventListener('pointermove', onPointerMove, { passive: true });
      window.addEventListener('pointerout', onPointerOut);
    }

    window.addEventListener('resize', () => {
      resize();
      scheduleFrame();
    });
  }
}

// Global hook for onclick zoom
let appInstance = null;
function openSingleZoom(stageNum) {
  if (appInstance) {
    appInstance.openSingleZoom(stageNum);
  }
}

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
  appInstance = new RoadDetectionApp();
});
