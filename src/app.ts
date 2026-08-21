/**
 * Road Detection Analysis Workspace Application Logic (TypeScript)
 */

interface PipelineMetrics {
  lengthKm: string;
  avgWidthM: string;
  costEstimate: string;
}

interface AnalysisResult {
  overlayUrl: string;
  collageUrl: string;
  geojsonUrl: string;
  metrics: PipelineMetrics;
}

class RoadDetectionApp {
  private fileInput: HTMLInputElement;
  private dropzone: HTMLElement;
  private dropzoneContent: HTMLElement;
  private uploadPreview: HTMLElement;
  private previewImg: HTMLImageElement;
  private fileInfo: HTMLElement;
  private removeFileBtn: HTMLButtonElement;

  private modelSelect: HTMLSelectElement;
  private toggleFoliage: HTMLInputElement;
  private toggleVector: HTMLInputElement;
  private btnExecute: HTMLButtonElement;
  private btnSpinner: HTMLElement;

  private statusBadge: HTMLElement;
  private placeholderState: HTMLElement;
  private outputImageContainer: HTMLElement;
  private outputImg: HTMLImageElement;

  private valLength: HTMLElement;
  private valWidth: HTMLElement;
  private valCost: HTMLElement;

  private btnGeojson: HTMLButtonElement;
  private btnCollage: HTMLButtonElement;

  private collageModal: HTMLElement;
  private modalCollageImg: HTMLImageElement;
  private closeModalBtn: HTMLButtonElement;

  private selectedFile: File | null = null;
  private isProcessing: boolean = false;
  private currentResult: AnalysisResult | null = null;

  constructor() {
    this.fileInput = document.getElementById('fileInput') as HTMLInputElement;
    this.dropzone = document.getElementById('dropzone') as HTMLElement;
    this.dropzoneContent = document.getElementById('dropzoneContent') as HTMLElement;
    this.uploadPreview = document.getElementById('uploadPreview') as HTMLElement;
    this.previewImg = document.getElementById('previewImg') as HTMLImageElement;
    this.fileInfo = document.getElementById('fileInfo') as HTMLElement;
    this.removeFileBtn = document.getElementById('removeFileBtn') as HTMLButtonElement;

    this.modelSelect = document.getElementById('modelSelect') as HTMLSelectElement;
    this.toggleFoliage = document.getElementById('toggleFoliage') as HTMLInputElement;
    this.toggleVector = document.getElementById('toggleVector') as HTMLInputElement;
    this.btnExecute = document.getElementById('btnExecute') as HTMLButtonElement;
    this.btnSpinner = document.getElementById('btnSpinner') as HTMLElement;

    this.statusBadge = document.getElementById('statusBadge') as HTMLElement;
    this.placeholderState = document.getElementById('placeholderState') as HTMLElement;
    this.outputImageContainer = document.getElementById('outputImageContainer') as HTMLElement;
    this.outputImg = document.getElementById('outputImg') as HTMLImageElement;

    this.valLength = document.getElementById('valLength') as HTMLElement;
    this.valWidth = document.getElementById('valWidth') as HTMLElement;
    this.valCost = document.getElementById('valCost') as HTMLElement;

    this.btnGeojson = document.getElementById('btnGeojson') as HTMLButtonElement;
    this.btnCollage = document.getElementById('btnCollage') as HTMLButtonElement;

    this.collageModal = document.getElementById('collageModal') as HTMLElement;
    this.modalCollageImg = document.getElementById('modalCollageImg') as HTMLImageElement;
    this.closeModalBtn = document.getElementById('closeModalBtn') as HTMLButtonElement;

    this.initEventListeners();
  }

  private initEventListeners(): void {
    // File upload events
    this.fileInput.addEventListener('change', (e: Event) => this.handleFileSelect(e));
    this.dropzone.addEventListener('dragover', (e: DragEvent) => {
      e.preventDefault();
      this.dropzone.classList.add('dragover');
    });
    this.dropzone.addEventListener('dragleave', () => this.dropzone.classList.remove('dragover'));
    this.dropzone.addEventListener('drop', (e: DragEvent) => {
      e.preventDefault();
      this.dropzone.classList.remove('dragover');
      if (e.dataTransfer && e.dataTransfer.files.length > 0) {
        this.setFile(e.dataTransfer.files[0]);
      }
    });

    this.removeFileBtn.addEventListener('click', (e: MouseEvent) => {
      e.stopPropagation();
      this.clearFile();
    });

    // Execute button click
    this.btnExecute.addEventListener('click', () => this.executePipeline());

    // Action buttons
    this.btnCollage.addEventListener('click', () => this.openCollageModal());
    this.closeModalBtn.addEventListener('click', () => this.closeCollageModal());
    this.collageModal.addEventListener('click', (e: MouseEvent) => {
      if (e.target === this.collageModal) this.closeCollageModal();
    });

    this.btnGeojson.addEventListener('click', () => this.downloadGeoJSON());
  }

  private handleFileSelect(e: Event): void {
    const target = e.target as HTMLInputElement;
    if (target.files && target.files.length > 0) {
      this.setFile(target.files[0]);
    }
  }

  private setFile(file: File): void {
    this.selectedFile = file;
    this.fileInfo.textContent = `${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)`;

    const reader = new FileReader();
    reader.onload = (e: ProgressEvent<FileReader>) => {
      if (e.target && typeof e.target.result === 'string') {
        this.previewImg.src = e.target.result;
        this.dropzoneContent.classList.add('hidden');
        this.uploadPreview.classList.remove('hidden');
      }
    };
    reader.readAsDataURL(file);
  }

  private clearFile(): void {
    this.selectedFile = null;
    this.fileInput.value = '';
    this.previewImg.src = '';
    this.uploadPreview.classList.add('hidden');
    this.dropzoneContent.classList.remove('hidden');
  }

  private executePipeline(): void {
    if (this.isProcessing) return;
    if (!this.selectedFile) {
      alert('Please upload a satellite image first.');
      return;
    }

    this.isProcessing = true;
    this.btnExecute.disabled = true;
    this.btnSpinner.classList.remove('hidden');
    
    const btnText = this.btnExecute.querySelector('.btn-text') as HTMLElement;
    btnText.textContent = 'Running 4-Stage AI...';

    // Update Status Badge
    this.statusBadge.textContent = 'RUNNING';
    this.statusBadge.className = 'status-badge running';

    const formData = new FormData();
    formData.append('file', this.selectedFile);
    formData.append('model', this.modelSelect.value);
    formData.append('foliage', this.toggleFoliage.checked ? 'true' : 'false');
    formData.append('vector', this.toggleVector.checked ? 'true' : 'false');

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
        this.statusBadge.textContent = 'COMPLETED';
        this.statusBadge.className = 'status-badge completed';
        
        this.renderResult({
          overlayUrl: data.overlayUrl,
          collageUrl: data.collageUrl,
          geojsonUrl: data.geojsonUrl,
          metrics: data.metrics
        });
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
      this.btnExecute.disabled = false;
      this.btnSpinner.classList.add('hidden');
      btnText.textContent = 'Execute 4-Stage AI Pipeline';
    });
  }

  private resetExecuteBtn(): void {
    this.statusBadge.textContent = 'STANDBY';
    this.statusBadge.className = 'status-badge standby';
  }

  private renderResult(result: AnalysisResult): void {
    this.currentResult = result;

    // Show Output Image Preview with cache buster to prevent cached image load
    const cacheBuster = `?t=${new Date().getTime()}`;
    this.outputImg.src = result.overlayUrl + cacheBuster;
    this.placeholderState.classList.add('hidden');
    this.outputImageContainer.classList.remove('hidden');

    // Update Metrics
    this.valLength.textContent = result.metrics.lengthKm;
    this.valWidth.textContent = result.metrics.avgWidthM;
    this.valCost.textContent = result.metrics.costEstimate;

    // Enable Action Buttons
    this.btnGeojson.disabled = false;
    this.btnGeojson.classList.remove('disabled');

    this.btnCollage.disabled = false;
    this.btnCollage.classList.remove('disabled');
  }

  private openCollageModal(): void {
    if (!this.currentResult) return;
    const cacheBuster = `?t=${new Date().getTime()}`;
    this.modalCollageImg.src = this.currentResult.collageUrl + cacheBuster;
    this.collageModal.classList.remove('hidden');
  }

  private closeCollageModal(): void {
    this.collageModal.classList.add('hidden');
  }

  private downloadGeoJSON(): void {
    if (!this.currentResult || !this.currentResult.geojsonUrl) return;
    const a = document.createElement('a');
    a.href = this.currentResult.geojsonUrl;
    a.download = 'extracted_road_network_20ft.geojson';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }
}

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
  new RoadDetectionApp();
});
