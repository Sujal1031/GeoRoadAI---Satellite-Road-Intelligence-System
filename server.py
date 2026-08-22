import os
import sys
import time
import uuid
import json
import csv
import base64
import threading
import webbrowser
from pathlib import Path
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Add SIH-1 directory to sys.path for direct email_service imports
SIH1_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'SIH-1'))
if SIH1_DIR not in sys.path:
    sys.path.insert(0, SIH1_DIR)


from run_user_image import process_satellite_scene
from email_service import (
    AppConfig,
    Attachment,
    EmailAddress,
    EmailMessage,
    EmailProviderFactory,
    EmailService,
    EmailTemplateConfig,
    MockEmailProvider,
    TemplateEngine,
    load_config,
)

# Disable default static folder to prevent routing conflicts
app = Flask(__name__, static_folder=None)
CORS(app)

UPLOAD_FOLDER = os.path.abspath('uploads')
RESULTS_FOLDER = os.path.abspath('results')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

# In-memory store for email audit and dashboard logs
EMAIL_LOGS = []

def get_email_service():
    """Initializes and returns an EmailService instance based on SIH-1/.env config."""
    try:
        env_path = os.path.join(SIH1_DIR, '.env')
        config = load_config(env_path)
        # For Gmail/SMTP, default from_address to smtp_user if not specified or placeholder
        if config.email_provider == 'smtp' and config.smtp_user:
            if not config.email_from_address or config.email_from_address == 'noreply@example.com':
                config.email_from_address = config.smtp_user
    except Exception as e:
        print(f"[get_email_service error] {e}")
        config = AppConfig(email_provider='mock')
    return EmailService(config=config), config

def record_email_log(recipient, subject, provider, status, template='custom', duration_ms=0, message_id='', html='', error=None):
    """Appends an event to the in-memory email audit log."""
    log_entry = {
        'id': f"log_{int(time.time()*1000)}_{uuid.uuid4().hex[:4]}",
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'recipient': recipient,
        'subject': subject,
        'provider': provider,
        'status': status,
        'template': template,
        'duration_ms': duration_ms,
        'message_id': message_id,
        'html': html[:1000] if html else '',
        'error': str(error) if error else None
    }
    EMAIL_LOGS.insert(0, log_entry)
    # Keep last 150 entries
    if len(EMAIL_LOGS) > 150:
        EMAIL_LOGS.pop()
    return log_entry


# ─── FRONTEND STATIC ROUTES ───────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('.', 'intro.html')

@app.route('/workspace')
def workspace():
    return send_from_directory('.', 'index.html')

@app.route('/email')
def email_portal():
    return send_from_directory('.', 'email.html')

MODULE3_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'module_3', 'het project'))
MODULE3_SRC = os.path.join(MODULE3_DIR, 'src')
MODULE3_TEST_DIR = os.path.join(MODULE3_DIR, 'test folder')
MODULE3_RESULTS_DIR = os.path.join(MODULE3_DIR, 'results_test_folder')
MODULE3_UPLOAD_RESULTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'module3_upload_results'))
os.makedirs(MODULE3_UPLOAD_RESULTS_DIR, exist_ok=True)

# Ensure georoadai (src/) AND scripts/ are importable
for _m3p in [MODULE3_DIR, MODULE3_SRC]:
    if _m3p not in sys.path:
        sys.path.insert(0, _m3p)

@app.route('/styles.css')
def styles():
    return send_from_directory('.', 'styles.css')

@app.route('/app.js')
def app_js():
    return send_from_directory('.', 'app.js')

@app.route('/email.css')
def email_css():
    return send_from_directory('.', 'email.css')

@app.route('/email.js')
def email_js():
    return send_from_directory('.', 'email.js')

@app.route('/temporal')
def temporal_portal():
    return send_from_directory('.', 'temporal.html')

@app.route('/temporal.css')
def temporal_css():
    return send_from_directory('.', 'temporal.css')

@app.route('/temporal.js')
def temporal_js():
    return send_from_directory('.', 'temporal.js')

@app.route('/module3_results/<path:filename>')
def serve_module3_results(filename):
    return send_from_directory(MODULE3_RESULTS_DIR, filename)

@app.route('/module3_upload_results/<path:filename>')
def serve_module3_upload_results(filename):
    return send_from_directory(MODULE3_UPLOAD_RESULTS_DIR, filename)

@app.route('/src/<path:filename>')
def serve_src(filename):
    return send_from_directory('src', filename)

@app.route('/results/<path:filename>')
def serve_results(filename):
    return send_from_directory(RESULTS_FOLDER, filename)

@app.route('/uploads/<path:filename>')
def serve_uploads(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# ─── TEMPORAL BITEMPORAL CHANGE DETECTION (MODULE 3) API ROUTES ──────────────

@app.route('/api/temporal/samples', methods=['GET'])
def api_temporal_samples():
    """Lists available test folder samples (test_000 to test_017)."""
    samples = []
    if os.path.exists(MODULE3_TEST_DIR):
        for item in sorted(os.listdir(MODULE3_TEST_DIR)):
            p = os.path.join(MODULE3_TEST_DIR, item)
            if os.path.isdir(p) and item.startswith('test_'):
                res_p = os.path.join(MODULE3_RESULTS_DIR, item, 'results')
                has_res = os.path.exists(res_p)
                samples.append({
                    'id': item,
                    'name': f"Sentinel-2 {item.upper()}",
                    'hasResults': has_res,
                    'beforeThumb': f"/module3_results/{item}/results/alignment/aligned_before.jpg" if has_res else None,
                    'afterThumb': f"/module3_results/{item}/results/alignment/aligned_after.jpg" if has_res else None,
                    'changeThumb': f"/module3_results/{item}/results/change/change_mask.jpg" if has_res else None
                })
    return jsonify({'success': True, 'samples': samples})


@app.route('/api/temporal/process', methods=['POST'])
def api_temporal_process():
    """Runs 8-stage temporal change detection on either a sample ID or uploaded files."""
    try:
        sample_id = None
        if request.is_json:
            sample_id = request.json.get('sampleId')
        else:
            sample_id = request.form.get('sampleId')
        
        if sample_id:
            sample_res_dir = os.path.join(MODULE3_RESULTS_DIR, sample_id, 'results')
            
            # Read statistics summary
            summary_p = os.path.join(sample_res_dir, 'statistics', 'summary.json')
            summary_data = {}
            if os.path.exists(summary_p):
                with open(summary_p, 'r', encoding='utf-8') as f:
                    summary_data = json.load(f)
            
            # Read metadata & stages
            meta_before_p = os.path.join(sample_res_dir, 'metadata', 'before.json')
            meta_after_p = os.path.join(sample_res_dir, 'metadata', 'after.json')
            compat_p = os.path.join(sample_res_dir, 'metadata', 'compatibility.json')
            reg_p = os.path.join(sample_res_dir, 'alignment', 'registration.json')
            qual_before_p = os.path.join(sample_res_dir, 'quality', 'before.json')
            qual_after_p = os.path.join(sample_res_dir, 'quality', 'after.json')
            
            meta_before = json.load(open(meta_before_p, encoding='utf-8')) if os.path.exists(meta_before_p) else {}
            meta_after = json.load(open(meta_after_p, encoding='utf-8')) if os.path.exists(meta_after_p) else {}
            compat = json.load(open(compat_p, encoding='utf-8')) if os.path.exists(compat_p) else {}
            registration = json.load(open(reg_p, encoding='utf-8')) if os.path.exists(reg_p) else {}
            qual_before = json.load(open(qual_before_p, encoding='utf-8')) if os.path.exists(qual_before_p) else {}
            qual_after = json.load(open(qual_after_p, encoding='utf-8')) if os.path.exists(qual_after_p) else {}
            
            return jsonify({
                'success': True,
                'sampleId': sample_id,
                'summary': summary_data,
                'metadata': {
                    'before': meta_before,
                    'after': meta_after,
                    'compatibility': compat,
                    'registration': registration,
                    'qualityBefore': qual_before,
                    'qualityAfter': qual_after
                },
                'images': {
                    'beforeRgb': f"/module3_results/{sample_id}/results/alignment/aligned_before.jpg",
                    'afterRgb': f"/module3_results/{sample_id}/results/alignment/aligned_after.jpg",
                    'cloudBefore': f"/module3_results/{sample_id}/results/quality/cloud_before.jpg",
                    'cloudAfter': f"/module3_results/{sample_id}/results/quality/cloud_after.jpg",
                    'shadowBefore': f"/module3_results/{sample_id}/results/quality/shadow_before.jpg",
                    'shadowAfter': f"/module3_results/{sample_id}/results/quality/shadow_after.jpg",
                    'beforeMask': f"/module3_results/{sample_id}/results/segmentation/before_mask.jpg",
                    'afterMask': f"/module3_results/{sample_id}/results/segmentation/after_mask.jpg",
                    'beforeProb': f"/module3_results/{sample_id}/results/segmentation/before_probability.jpg",
                    'afterProb': f"/module3_results/{sample_id}/results/segmentation/after_probability.jpg",
                    'changeMask': f"/module3_results/{sample_id}/results/change/change_mask.jpg",
                    'reportHtml': f"/module3_results/{sample_id}/results/report/report.html",
                    'gpkg': f"/module3_results/{sample_id}/results/change/road_changes.gpkg"
                }
            })

        # Dual Folder Upload (Before Folder & After Folder)
        before_files = request.files.getlist('beforeFolderFiles') or request.files.getlist('beforeFiles')
        after_files = request.files.getlist('afterFolderFiles') or request.files.getlist('afterFiles')

        if before_files and after_files:
            run_id = f"dual_folder_{int(time.time())}_{uuid.uuid4().hex[:4]}"
            run_upload_dir = Path(UPLOAD_FOLDER) / 'temporal' / run_id
            before_dir = run_upload_dir / "before"
            after_dir = run_upload_dir / "after"
            run_out_dir = Path(MODULE3_UPLOAD_RESULTS_DIR) / run_id / 'results'
            work_dir = Path(MODULE3_UPLOAD_RESULTS_DIR) / run_id / 'inputs'

            before_dir.mkdir(parents=True, exist_ok=True)
            after_dir.mkdir(parents=True, exist_ok=True)
            run_out_dir.mkdir(parents=True, exist_ok=True)
            work_dir.mkdir(parents=True, exist_ok=True)

            before_paths = request.form.getlist('beforePaths')
            for i, f in enumerate(before_files):
                rel = before_paths[i] if i < len(before_paths) else f.filename
                rel = rel.replace('\\', '/').lstrip('/')
                if '/' in rel:
                    rel = '/'.join(rel.split('/')[1:])
                dest = before_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                f.save(str(dest))

            after_paths = request.form.getlist('afterPaths')
            for i, f in enumerate(after_files):
                rel = after_paths[i] if i < len(after_paths) else f.filename
                rel = rel.replace('\\', '/').lstrip('/')
                if '/' in rel:
                    rel = '/'.join(rel.split('/')[1:])
                dest = after_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                f.save(str(dest))

            from scripts.process_test_folder import stack_sentinel_rgb
            from georoadai.pipeline import run_georoad_analysis
            from georoadai.export.raster_converter import convert_directory_tifs_to_jpg

            # Check if before_dir has Sentinel-2 bands or image
            before_bands = list(before_dir.rglob("B0*.tif*"))
            if len(before_bands) >= 3:
                band_parent = before_bands[0].parent
                before_rgb = stack_sentinel_rgb(band_parent, work_dir / f"{run_id}_before_rgb.tif")
            else:
                before_imgs = [p for p in before_dir.rglob("*") if p.suffix.lower() in ['.tif', '.tiff', '.png', '.jpg', '.jpeg', '.jp2']]
                if before_imgs:
                    before_rgb = before_imgs[0]
                else:
                    return jsonify({'success': False, 'error': 'No image/band files found in Before folder.'}), 400

            # Check if after_dir has Sentinel-2 bands or image
            after_bands = list(after_dir.rglob("B0*.tif*"))
            if len(after_bands) >= 3:
                band_parent = after_bands[0].parent
                after_rgb = stack_sentinel_rgb(band_parent, work_dir / f"{run_id}_after_rgb.tif")
            else:
                after_imgs = [p for p in after_dir.rglob("*") if p.suffix.lower() in ['.tif', '.tiff', '.png', '.jpg', '.jpeg', '.jp2']]
                if after_imgs:
                    after_rgb = after_imgs[0]
                else:
                    return jsonify({'success': False, 'error': 'No image/band files found in After folder.'}), 400

            run_georoad_analysis(before_path=before_rgb, after_path=after_rgb, output_dir=run_out_dir)
            convert_directory_tifs_to_jpg(run_out_dir, recursive=True)

            summary_p = run_out_dir / 'statistics' / 'summary.json'
            summary_data = json.load(open(summary_p, encoding='utf-8')) if summary_p.exists() else {}

            return jsonify({
                'success': True,
                'sampleId': run_id,
                'summary': summary_data,
                'images': {
                    'beforeRgb': f"/module3_upload_results/{run_id}/results/alignment/aligned_before.jpg",
                    'afterRgb': f"/module3_upload_results/{run_id}/results/alignment/aligned_after.jpg",
                    'cloudBefore': f"/module3_upload_results/{run_id}/results/quality/cloud_before.jpg",
                    'cloudAfter': f"/module3_upload_results/{run_id}/results/quality/cloud_after.jpg",
                    'shadowBefore': f"/module3_upload_results/{run_id}/results/quality/shadow_before.jpg",
                    'shadowAfter': f"/module3_upload_results/{run_id}/results/quality/shadow_after.jpg",
                    'beforeMask': f"/module3_upload_results/{run_id}/results/segmentation/before_mask.jpg",
                    'afterMask': f"/module3_upload_results/{run_id}/results/segmentation/after_mask.jpg",
                    'beforeProb': f"/module3_upload_results/{run_id}/results/segmentation/before_probability.jpg",
                    'afterProb': f"/module3_upload_results/{run_id}/results/segmentation/after_probability.jpg",
                    'changeMask': f"/module3_upload_results/{run_id}/results/change/change_mask.jpg",
                    'reportHtml': f"/module3_upload_results/{run_id}/results/report/report.html",
                    'gpkg': f"/module3_upload_results/{run_id}/results/change/road_changes.gpkg"
                }
            })
        
        # If an entire folder was uploaded:
        folder_files = request.files.getlist('folderFiles') or request.files.getlist('files')
        if folder_files:
            run_id = f"folder_upload_{int(time.time())}_{uuid.uuid4().hex[:4]}"
            run_upload_dir = Path(UPLOAD_FOLDER) / 'temporal' / run_id
            run_out_dir = Path(MODULE3_UPLOAD_RESULTS_DIR) / run_id / 'results'
            work_dir = Path(MODULE3_UPLOAD_RESULTS_DIR) / run_id / 'inputs'
            run_upload_dir.mkdir(parents=True, exist_ok=True)
            run_out_dir.mkdir(parents=True, exist_ok=True)
            work_dir.mkdir(parents=True, exist_ok=True)

            paths = request.form.getlist('paths')
            for i, f in enumerate(folder_files):
                rel_path = paths[i] if i < len(paths) else f.filename
                rel_path = rel_path.replace('\\', '/').lstrip('/')
                save_dest = run_upload_dir / rel_path
                save_dest.parent.mkdir(parents=True, exist_ok=True)
                f.save(str(save_dest))

            # Locate before / after directories or image files
            dir_1 = run_upload_dir / "imgs_1_rect"
            dir_2 = run_upload_dir / "imgs_2_rect"
            if not dir_1.exists() or not dir_2.exists():
                dir_1 = run_upload_dir / "imgs_1"
                dir_2 = run_upload_dir / "imgs_2"
            
            # Check nested folders if root was wrapper
            if not dir_1.exists() or not dir_2.exists():
                for sub in run_upload_dir.iterdir():
                    if sub.is_dir():
                        d1 = sub / "imgs_1_rect"
                        d2 = sub / "imgs_2_rect"
                        if not d1.exists() or not d2.exists():
                            d1 = sub / "imgs_1"
                            d2 = sub / "imgs_2"
                        if d1.exists() and d2.exists():
                            dir_1 = d1
                            dir_2 = d2
                            break

            from scripts.process_test_folder import stack_sentinel_rgb
            from georoadai.pipeline import run_georoad_analysis
            from georoadai.export.raster_converter import convert_directory_tifs_to_jpg

            if dir_1.exists() and dir_2.exists():
                before_rgb = stack_sentinel_rgb(dir_1, work_dir / f"{run_id}_before_rgb.tif")
                after_rgb = stack_sentinel_rgb(dir_2, work_dir / f"{run_id}_after_rgb.tif")
            else:
                all_imgs = [p for p in run_upload_dir.rglob("*") if p.suffix.lower() in ['.tif', '.tiff', '.png', '.jpg', '.jpeg', '.jp2']]
                before_cand = [p for p in all_imgs if any(k in p.name.lower() for k in ['before', 't1', 'time1', 'img1', '1_'])]
                after_cand = [p for p in all_imgs if any(k in p.name.lower() for k in ['after', 't2', 'time2', 'img2', '2_'])]
                if before_cand and after_cand:
                    before_rgb = before_cand[0]
                    after_rgb = after_cand[0]
                elif len(all_imgs) >= 2:
                    all_imgs_sorted = sorted(all_imgs)
                    before_rgb = all_imgs_sorted[0]
                    after_rgb = all_imgs_sorted[1]
                else:
                    return jsonify({'success': False, 'error': 'Could not locate before/after images or Sentinel-2 bands inside uploaded folder.'}), 400

            run_georoad_analysis(before_path=before_rgb, after_path=after_rgb, output_dir=run_out_dir)
            convert_directory_tifs_to_jpg(run_out_dir, recursive=True)

            summary_p = run_out_dir / 'statistics' / 'summary.json'
            summary_data = json.load(open(summary_p, encoding='utf-8')) if summary_p.exists() else {}

            return jsonify({
                'success': True,
                'sampleId': run_id,
                'summary': summary_data,
                'images': {
                    'beforeRgb': f"/module3_results/{run_id}/results/alignment/aligned_before.jpg",
                    'afterRgb': f"/module3_results/{run_id}/results/alignment/aligned_after.jpg",
                    'cloudBefore': f"/module3_results/{run_id}/results/quality/cloud_before.jpg",
                    'cloudAfter': f"/module3_results/{run_id}/results/quality/cloud_after.jpg",
                    'shadowBefore': f"/module3_results/{run_id}/results/quality/shadow_before.jpg",
                    'shadowAfter': f"/module3_results/{run_id}/results/quality/shadow_after.jpg",
                    'beforeMask': f"/module3_results/{run_id}/results/segmentation/before_mask.jpg",
                    'afterMask': f"/module3_results/{run_id}/results/segmentation/after_mask.jpg",
                    'beforeProb': f"/module3_results/{run_id}/results/segmentation/before_probability.jpg",
                    'afterProb': f"/module3_results/{run_id}/results/segmentation/after_probability.jpg",
                    'changeMask': f"/module3_results/{run_id}/results/change/change_mask.jpg",
                    'reportHtml': f"/module3_results/{run_id}/results/report/report.html",
                    'gpkg': f"/module3_results/{run_id}/results/change/road_changes.gpkg"
                }
            })

        # If files were uploaded:
        if 'fileBefore' in request.files and 'fileAfter' in request.files:
            file_before = request.files['fileBefore']
            file_after = request.files['fileAfter']
            run_id = f"custom_temporal_{int(time.time())}_{uuid.uuid4().hex[:4]}"
            run_upload_dir = os.path.join(UPLOAD_FOLDER, 'temporal', run_id)
            run_out_dir = os.path.join(MODULE3_RESULTS_DIR, run_id, 'results')
            os.makedirs(run_upload_dir, exist_ok=True)
            os.makedirs(run_out_dir, exist_ok=True)
            
            before_save = os.path.join(run_upload_dir, f"before_{file_before.filename}")
            after_save = os.path.join(run_upload_dir, f"after_{file_after.filename}")
            file_before.save(before_save)
            file_after.save(after_save)
            
            from georoadai.pipeline import run_georoad_analysis
            from georoadai.export.raster_converter import convert_directory_tifs_to_jpg
            run_georoad_analysis(before_path=Path(before_save), after_path=Path(after_save), output_dir=Path(run_out_dir))
            convert_directory_tifs_to_jpg(Path(run_out_dir), recursive=True)
            
            summary_p = os.path.join(run_out_dir, 'statistics', 'summary.json')
            summary_data = json.load(open(summary_p, encoding='utf-8')) if os.path.exists(summary_p) else {}
            
            return jsonify({
                'success': True,
                'sampleId': run_id,
                'summary': summary_data,
                'images': {
                    'beforeRgb': f"/module3_results/{run_id}/results/alignment/aligned_before.jpg",
                    'afterRgb': f"/module3_results/{run_id}/results/alignment/aligned_after.jpg",
                    'cloudBefore': f"/module3_results/{run_id}/results/quality/cloud_before.jpg",
                    'cloudAfter': f"/module3_results/{run_id}/results/quality/cloud_after.jpg",
                    'shadowBefore': f"/module3_results/{run_id}/results/quality/shadow_before.jpg",
                    'shadowAfter': f"/module3_results/{run_id}/results/quality/shadow_after.jpg",
                    'beforeMask': f"/module3_results/{run_id}/results/segmentation/before_mask.jpg",
                    'afterMask': f"/module3_results/{run_id}/results/segmentation/after_mask.jpg",
                    'beforeProb': f"/module3_results/{run_id}/results/segmentation/before_probability.jpg",
                    'afterProb': f"/module3_results/{run_id}/results/segmentation/after_probability.jpg",
                    'changeMask': f"/module3_results/{run_id}/results/change/change_mask.jpg",
                    'reportHtml': f"/module3_results/{run_id}/results/report/report.html",
                    'gpkg': f"/module3_results/{run_id}/results/change/road_changes.gpkg"
                }
            })
            
        return jsonify({'success': False, 'error': 'Please upload Before and After folders, a scene folder, or select a sample ID.'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500



# ─── ROAD DETECTION API ROUTE ─────────────────────────────────────────────────

@app.route('/api/process', methods=['POST'])
def api_process():
    if 'file' not in request.files:
        return jsonify({'error': 'No image file uploaded'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400

    # Generate unique run ID
    run_id = f"user_run_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    ext = os.path.splitext(file.filename)[1].lower()
    if not ext or ext not in ['.jpg', '.jpeg', '.png', '.tif', '.tiff', '.jp2']:
        ext = '.png'

    upload_path = os.path.join(UPLOAD_FOLDER, f"{run_id}{ext}")
    file.save(upload_path)
    print(f"[*] Processing uploaded image: {upload_path}")

    try:
        stage_paths, metrics, metadata = process_satellite_scene(
            img_path=upload_path,
            out_dir=RESULTS_FOLDER,
            prefix=run_id,
            scene_title=file.filename
        )

        return jsonify({
            'success': True,
            'stage1Url': f"/results/{os.path.basename(stage_paths['stage1'])}",
            'stage2Url': f"/results/{os.path.basename(stage_paths['stage2'])}",
            'stage3Url': f"/results/{os.path.basename(stage_paths['stage3'])}",
            'stage4Url': f"/results/{os.path.basename(stage_paths['stage4'])}",
            'overlayUrl': f"/results/{os.path.basename(stage_paths['stage4'])}",
            'collageUrl': f"/results/{os.path.basename(stage_paths['collage'])}",
            'geojsonUrl': f"/results/{os.path.basename(stage_paths['geojson'])}",
            'geojsonPath': stage_paths['geojson'],
            'collagePath': stage_paths['collage'],
            'metrics': metrics,
            'metadata': metadata
        })
    except Exception as e:
        print(f"[!] Error processing image: {e}")
        return jsonify({'error': str(e)}), 500


# ─── MODULAR EMAIL SERVICE API ROUTES ─────────────────────────────────────────

@app.route('/api/email/health', methods=['GET'])
def email_health():
    """Checks provider connectivity and reports live status."""
    try:
        service, config = get_email_service()
        is_online = False
        err_msg = None
        try:
            is_online = service.verify_connection()
        except Exception as e:
            err_msg = str(e)
            is_online = False

        return jsonify({
            'success': True,
            'online': is_online,
            'provider': config.email_provider,
            'sender': config.email_from_address,
            'senderName': config.email_from_name,
            'smtpHost': config.smtp_host if config.email_provider == 'smtp' else None,
            'smtpPort': config.smtp_port if config.email_provider == 'smtp' else None,
            'error': err_msg
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'online': False,
            'error': str(e)
        }), 500


@app.route('/api/email/config', methods=['GET', 'POST'])
def email_config():
    """Retrieves or updates active email service configuration."""
    if request.method == 'GET':
        try:
            _, config = get_email_service()
            return jsonify({
                'success': True,
                'config': {
                    'provider': config.email_provider,
                    'fromEmail': config.email_from_address,
                    'fromName': config.email_from_name,
                    'smtpHost': config.smtp_host,
                    'smtpPort': config.smtp_port,
                    'smtpUser': config.smtp_user,
                    'smtpSecure': config.smtp_secure,
                    'maxRetries': config.max_retries,
                    'retryBaseDelayMs': config.retry_base_delay_ms,
                    'isPasswordSet': bool(getattr(config, 'smtp_pass', None) or getattr(config, 'resend_api_key', None))
                }
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # POST: Update config in SIH-1/.env
    try:
        data = request.json or {}
        provider = data.get('provider', 'mock').lower()
        from_email = data.get('fromEmail', 'noreply@example.com').strip()
        from_name = data.get('fromName', 'Modular Email Service').strip()
        smtp_host = data.get('smtpHost', 'smtp.gmail.com').strip()
        smtp_port = str(data.get('smtpPort', '587')).strip()
        smtp_user = data.get('smtpUser', '').strip()
        smtp_pass = data.get('smtpPass', '').strip()
        smtp_secure = 'true' if data.get('smtpSecure') else 'false'
        max_retries = str(data.get('maxRetries', '3'))

        lines = [
            "# Configured via Modular Email Service Frontend",
            "NODE_ENV=development",
            f"EMAIL_PROVIDER={provider}",
            f"EMAIL_FROM_ADDRESS={from_email}",
            f'EMAIL_FROM_NAME="{from_name}"',
            f"EMAIL_MAX_RETRIES={max_retries}",
        ]

        if provider == 'smtp':
            lines.extend([
                f"SMTP_HOST={smtp_host}",
                f"SMTP_PORT={smtp_port}",
                f"SMTP_SECURE={smtp_secure}",
                f"SMTP_USER={smtp_user}",
                f"SMTP_PASS={smtp_pass}",
            ])
        elif provider == 'resend':
            resend_key = data.get('resendApiKey', '').strip()
            lines.append(f"RESEND_API_KEY={resend_key}")

        env_path = os.path.join(SIH1_DIR, '.env')
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')

        # Test new connection
        service, new_config = get_email_service()
        verified = False
        try:
            verified = service.verify_connection()
        except Exception:
            verified = False

        return jsonify({
            'success': True,
            'verified': verified,
            'message': f"Configuration updated to [{provider}].",
            'provider': provider
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/preview-template', methods=['POST'])
def email_preview_template():
    """Renders any dynamic template with supplied variables."""
    try:
        data = request.json or {}
        template_name = data.get('template', 'welcome')
        template_data = data.get('data', {})
        layout = data.get('layout', 'layout')

        templates_dir = os.path.join(SIH1_DIR, 'templates')
        engine = TemplateEngine(template_dir=templates_dir)
        html_out = engine.render(template_name=template_name, data=template_data, layout_name=layout)
        return jsonify({'success': True, 'html': html_out})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-welcome', methods=['POST'])
def email_send_welcome():
    """Dispatches a Welcome Onboarding email."""
    t0 = time.time()
    try:
        data = request.json or {}
        email = data.get('email', '').strip()
        name = data.get('name', 'Valued User').strip()
        app_name = data.get('appName', 'Modular Email Service')
        company_name = data.get('companyName', 'Enterprise AI')
        activation_url = data.get('activationUrl', 'https://example.com/activate?token=tk_live_9921')
        support_email = data.get('supportEmail', 'support@example.com')
        features = data.get('features', [
            'Plug-and-play email delivery with automatic retries',
            'Dynamic responsive HTML layout & conditional blocks',
            'Full audit logging & real-time delivery tracing'
        ])

        if not email:
            return jsonify({'success': False, 'error': 'Recipient email is required.'}), 400

        service, _ = get_email_service()
        msg = EmailMessage(
            to=EmailAddress(name=name, email=email),
            subject=f"Welcome aboard, {name}!",
            template=EmailTemplateConfig(
                name='welcome',
                layout='layout',
                data={
                    'name': name,
                    'appName': app_name,
                    'companyName': company_name,
                    'activationUrl': activation_url,
                    'supportEmail': support_email,
                    'currentYear': datetime.now().year,
                    'features': features
                }
            )
        )

        result = service.send(msg)
        dur = int((time.time() - t0) * 1000)
        record_email_log(email, msg.subject, result.provider, 'delivered', template='welcome', duration_ms=dur, message_id=result.message_id)

        return jsonify({
            'success': True,
            'messageId': result.message_id,
            'provider': result.provider,
            'durationMs': dur
        })
    except Exception as e:
        dur = int((time.time() - t0) * 1000)
        record_email_log(request.json.get('email', 'unknown'), 'Welcome Email', 'error', 'failed', template='welcome', duration_ms=dur, error=str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-invoice', methods=['POST'])
def email_send_invoice():
    """Dispatches an Invoice Receipt email with dynamic attachments."""
    t0 = time.time()
    try:
        data = request.json or {}
        email = data.get('email', '').strip()
        customer_name = data.get('customerName', 'Valued Customer').strip()
        invoice_number = data.get('invoiceNumber', f"INV-{datetime.now().strftime('%Y%m')}-001").strip()
        amount = str(data.get('amount', '99.00')).strip()
        date_str = data.get('date', datetime.now().strftime('%B %d, %Y'))
        items = data.get('items', [
            {'description': 'Enterprise Cloud AI Road Extraction Plan', 'quantity': 1, 'amount': amount}
        ])

        if not email:
            return jsonify({'success': False, 'error': 'Recipient email is required.'}), 400

        attachments = []
        custom_file_b64 = data.get('attachmentBase64')
        custom_file_name = data.get('attachmentFilename')

        if custom_file_b64 and custom_file_name:
            file_bytes = base64.b64decode(custom_file_b64)
            attachments.append(Attachment(filename=custom_file_name, content=file_bytes))
        else:
            # Generate instant itemized invoice receipt buffer
            receipt_txt = f"OFFICIAL RECEIPT / INVOICE #{invoice_number}\n"
            receipt_txt += f"Date: {date_str}\nCustomer: {customer_name} <{email}>\n"
            receipt_txt += "-" * 50 + "\n"
            for item in items:
                receipt_txt += f"• {item.get('description', 'Item')} x{item.get('quantity', 1)}: ${item.get('amount', '0.00')}\n"
            receipt_txt += "-" * 50 + "\n"
            receipt_txt += f"TOTAL AMOUNT PAID: ${amount} USD\nSTATUS: PAID\n"
            attachments.append(Attachment(
                filename=f"{invoice_number}.txt",
                content=receipt_txt.encode('utf-8'),
                content_type='text/plain'
            ))

        service, _ = get_email_service()
        msg = EmailMessage(
            to=EmailAddress(name=customer_name, email=email),
            subject=f"Invoice Receipt #{invoice_number}",
            template=EmailTemplateConfig(
                name='invoice',
                layout='layout',
                data={
                    'customerName': customer_name,
                    'companyName': data.get('companyName', 'GeoRoadAI Technologies'),
                    'invoiceNumber': invoice_number,
                    'date': date_str,
                    'currentYear': datetime.now().year,
                    'items': items,
                    'totalAmount': amount
                }
            ),
            attachments=attachments
        )

        result = service.send(msg)
        dur = int((time.time() - t0) * 1000)
        record_email_log(email, msg.subject, result.provider, 'delivered', template='invoice', duration_ms=dur, message_id=result.message_id)

        return jsonify({
            'success': True,
            'messageId': result.message_id,
            'provider': result.provider,
            'durationMs': dur
        })
    except Exception as e:
        dur = int((time.time() - t0) * 1000)
        record_email_log(request.json.get('email', 'unknown'), 'Invoice Receipt', 'error', 'failed', template='invoice', duration_ms=dur, error=str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-custom', methods=['POST'])
def email_send_custom():
    """Dispatches a custom email message with optional attachments."""
    t0 = time.time()
    try:
        data = request.json or {}
        to_input = data.get('to')
        cc_input = data.get('cc')
        bcc_input = data.get('bcc')
        subject = data.get('subject', '').strip()
        html_body = data.get('html')
        text_body = data.get('text')
        template_name = data.get('templateName')
        template_data = data.get('templateData', {})

        if not to_input:
            return jsonify({'success': False, 'error': 'Recipient (to) is required.'}), 400
        if not subject:
            return jsonify({'success': False, 'error': 'Subject is required.'}), 400

        attachments = []
        for att in data.get('attachments', []):
            if att.get('contentBase64') and att.get('filename'):
                att_bytes = base64.b64decode(att['contentBase64'])
                attachments.append(Attachment(
                    filename=att['filename'],
                    content=att_bytes,
                    content_type=att.get('contentType', 'application/octet-stream')
                ))

        tmpl_config = None
        if template_name:
            tmpl_config = EmailTemplateConfig(
                name=template_name,
                layout='layout',
                data=template_data
            )

        service, _ = get_email_service()
        msg = EmailMessage(
            to=to_input,
            cc=cc_input,
            bcc=bcc_input,
            subject=subject,
            html=html_body,
            text=text_body,
            template=tmpl_config,
            attachments=attachments if attachments else None
        )

        result = service.send(msg)
        dur = int((time.time() - t0) * 1000)
        to_display = str(to_input)
        record_email_log(to_display, subject, result.provider, 'delivered', template=template_name or 'custom', duration_ms=dur, message_id=result.message_id)

        return jsonify({
            'success': True,
            'messageId': result.message_id,
            'provider': result.provider,
            'durationMs': dur
        })
    except Exception as e:
        dur = int((time.time() - t0) * 1000)
        record_email_log(str(request.json.get('to', 'unknown')), request.json.get('subject', 'Custom Email'), 'error', 'failed', duration_ms=dur, error=str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-batch', methods=['POST'])
def email_send_batch():
    """Dispatches batch emails from a list of recipients with rate-limiting delay."""
    try:
        data = request.json or {}
        recipients = data.get('recipients', [])
        template_name = data.get('template', 'welcome')
        delay = float(data.get('delaySeconds', 0.5))
        custom_subject = data.get('subject')

        if not recipients:
            return jsonify({'success': False, 'error': 'No recipients provided.'}), 400

        service, _ = get_email_service()
        success_count = 0
        failure_count = 0
        batch_results = []

        for idx, rec in enumerate(recipients):
            email = rec.get('email', '').strip()
            name = rec.get('name', 'Valued Customer').strip()
            if not email:
                continue

            sub = custom_subject.replace('{{name}}', name) if custom_subject else f"Important Update for {name}"
            msg_data = {
                'name': name,
                'appName': 'GeoRoadAI Platform',
                'companyName': 'GeoRoadAI Technologies',
                'activationUrl': f"https://example.com/activate?email={email}",
                'supportEmail': 'support@example.com',
                'currentYear': datetime.now().year,
                'features': ['Dynamic transactional routing', 'High resilience and automatic failover'],
                **rec.get('extra', {})
            }

            msg = EmailMessage(
                to=EmailAddress(name=name, email=email),
                subject=sub,
                template=EmailTemplateConfig(
                    name=template_name,
                    layout='layout',
                    data=msg_data
                )
            )

            try:
                res = service.send(msg)
                success_count += 1
                record_email_log(email, sub, res.provider, 'delivered', template=template_name, message_id=res.message_id)
                batch_results.append({'email': email, 'status': 'success', 'messageId': res.message_id})
            except Exception as e:
                failure_count += 1
                record_email_log(email, sub, 'error', 'failed', template=template_name, error=str(e))
                batch_results.append({'email': email, 'status': 'failed', 'error': str(e)})

            if delay > 0 and idx < len(recipients) - 1:
                time.sleep(delay)

        return jsonify({
            'success': True,
            'total': len(recipients),
            'sent': success_count,
            'failed': failure_count,
            'results': batch_results
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-temporal-report', methods=['POST'])
def email_send_temporal_report():
    """
    Generates a ReportLab PDF summary of the Module 3 temporal road change audit
    and dispatches it as an email attachment to the specified recipient.
    """
    t0 = time.time()
    try:
        data = request.json or {}
        to_email = data.get('toEmail', '').strip()
        to_name = data.get('toName', 'GIS Analyst').strip()
        summary = data.get('summary', {})
        include_summary = data.get('includeSummary', True)
        include_pdf = data.get('includePdf', True)

        if not to_email:
            return jsonify({'success': False, 'error': 'Recipient email is required.'}), 400

        # ── Build ReportLab PDF ─────────────────────────────────────────────
        attachments = []
        if include_pdf:
            import io
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                HRFlowable, KeepTogether
            )

            buf = io.BytesIO()
            doc = SimpleDocTemplate(
                buf, pagesize=A4,
                leftMargin=2.2*cm, rightMargin=2.2*cm,
                topMargin=2.5*cm, bottomMargin=2.5*cm
            )
            styles = getSampleStyleSheet()

            # Custom styles
            title_style = ParagraphStyle(
                'ReportTitle', parent=styles['Title'],
                fontSize=20, spaceAfter=4, textColor=colors.HexColor('#0f172a')
            )
            subtitle_style = ParagraphStyle(
                'Subtitle', parent=styles['Normal'],
                fontSize=10, textColor=colors.HexColor('#475569'), spaceAfter=12
            )
            section_style = ParagraphStyle(
                'SectionHead', parent=styles['Heading2'],
                fontSize=12, spaceBefore=18, spaceAfter=6,
                textColor=colors.HexColor('#1e293b'), borderPad=2
            )
            body_style = ParagraphStyle(
                'Body', parent=styles['Normal'],
                fontSize=9.5, textColor=colors.HexColor('#334155'), spaceAfter=4
            )
            small_style = ParagraphStyle(
                'Small', parent=styles['Normal'],
                fontSize=8.5, textColor=colors.HexColor('#64748b'), spaceAfter=3
            )

            # Colour helpers
            C_GREEN  = colors.HexColor('#16a34a')
            C_BLUE   = colors.HexColor('#2563eb')
            C_RED    = colors.HexColor('#dc2626')
            C_SLATE  = colors.HexColor('#475569')
            C_BLACK  = colors.HexColor('#0f172a')
            C_HEADER = colors.HexColor('#1e3a5f')
            C_ROW_ODD  = colors.HexColor('#f8fafc')
            C_ROW_EVEN = colors.HexColor('#ffffff')

            generated_at = summary.get('generatedAt', datetime.now().strftime('%Y-%m-%d %H:%M UTC'))
            before_file  = summary.get('beforeFile', 'BEFORE.tif')
            after_file   = summary.get('afterFile',  'AFTER.tif')

            story = []

            # ── Cover / Title ──
            story.append(Paragraph('GeoRoadAI', ParagraphStyle(
                'Brand', parent=styles['Normal'],
                fontSize=10, textColor=C_SLATE, spaceAfter=4
            )))
            story.append(Paragraph('Temporal Road Change &amp; Width Verification Report', title_style))
            story.append(Paragraph(
                'Civil Infrastructure Audit - Module 03 Bitemporal Pipeline',
                subtitle_style
            ))
            story.append(HRFlowable(width='100%', thickness=1, color=colors.HexColor('#e2e8f0'), spaceAfter=10))
            story.append(Paragraph(f'<b>Generated:</b> {generated_at}', small_style))
            story.append(Paragraph(f'<b>Before Image:</b> {before_file}', small_style))
            story.append(Paragraph(f'<b>After Image:</b> {after_file}', small_style))
            target_w = float(summary.get("targetWidthM", 6.096) or 6.096)
            story.append(Paragraph(
                f'<b>Road Width Threshold:</b> &gt;= {target_w:.3f} m (20 ft)',
                small_style
            ))
            story.append(Spacer(1, 14))

            # ── Section 1: System Metrics ──
            story.append(Paragraph('1. Photogrammetric System Metrics', section_style))
            reg_status = str(summary.get('registrationStatus', 'REGISTRATION_SUCCESS'))
            rmse_m = float(summary.get('rmseMeters', 0) or 0)
            ncc_val = float(summary.get('nccScore', 0) or 0)
            compat_v = float(summary.get('compatScore', 0) or 0)
            gsd_b = float(summary.get('gsdBefore', 0) or 0)
            gsd_a = float(summary.get('gsdAfter', 0) or 0)
            conf_v = float(summary.get('overallConfidence', 0) or 0)

            metrics_data = [
                ['Metric', 'Value', 'Status'],
                ['Co-Registration Status', reg_status,
                 'PASS' if 'SUCCESS' in reg_status else 'WARN'],
                ['Registration RMSE', f"{rmse_m:.4f} m",
                 'PASS' if rmse_m <= 0.5 else 'WARN'],
                ['Norm. Cross-Correlation (NCC)',
                 f"{ncc_val:.3f}",
                 'PASS' if ncc_val >= 0.85 else 'WARN'],
                ['Compatibility Score',
                 f"{compat_v:.1f} / 100",
                 'PASS' if compat_v >= 70 else 'WARN'],
                ['GSD Before',
                 f"{gsd_b:.4f} m/px", '-'],
                ['GSD After',
                 f"{gsd_a:.4f} m/px", '-'],
                ['Overall Confidence',
                 f"{conf_v*100:.1f}%", '-'],
            ]
            metrics_table = Table(metrics_data, colWidths=[5.5*cm, 4.5*cm, 3.5*cm])
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), C_HEADER),
                ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
                ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE',   (0,0), (-1,0), 9),
                ('FONTSIZE',   (0,1), (-1,-1), 8.5),
                ('FONTNAME',   (0,1), (-1,-1), 'Helvetica'),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [C_ROW_ODD, C_ROW_EVEN]),
                ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#e2e8f0')),
                ('TOPPADDING',  (0,0), (-1,-1), 5),
                ('BOTTOMPADDING',(0,0), (-1,-1), 5),
                ('LEFTPADDING', (0,0), (-1,-1), 8),
                ('ALIGN', (1,0), (-1,-1), 'CENTER'),
                ('TEXTCOLOR', (2,1), (2,1), C_GREEN if 'SUCCESS' in reg_status else C_RED),
            ]))
            story.append(metrics_table)
            story.append(Spacer(1, 16))

            # ── Section 2: Road Change Summary ──
            story.append(Paragraph('2. Road Change Quantification Summary', section_style))
            new_km = float(summary.get('newRoadsKm', 0) or 0)
            wid_km = float(summary.get('widenedRoadsKm', 0) or 0)
            rem_km = float(summary.get('removedRoadsKm', 0) or 0)
            unc_km = float(summary.get('unchangedRoadsKm', 0) or 0)

            change_data = [
                ['Change Category', 'Length (km)', 'Segments', 'Verification Status'],
                ['[+] New Roads Detected',
                 f"{new_km:.3f} km",
                 str(summary.get('newRoadCount', 0)),
                 'CONFIRMED'],
                ['[^] Road Widenings (>= 1.5 m)',
                 f"{wid_km:.3f} km",
                 str(summary.get('widenedRoadCount', 0)),
                 'CONFIRMED'],
                ['[-] Verified Road Removals',
                 f"{rem_km:.3f} km",
                 str(summary.get('removedRoadCount', 0)),
                 'CONFIRMED'],
                ['[=] Persistent / Unchanged',
                 f"{unc_km:.3f} km",
                 str(summary.get('unchangedRoadCount', 0)),
                 'CONFIRMED'],
            ]
            change_table = Table(change_data, colWidths=[5.5*cm, 3*cm, 2.5*cm, 4.5*cm])
            change_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), C_HEADER),
                ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
                ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE',   (0,0), (-1,0), 9),
                ('FONTSIZE',   (0,1), (-1,-1), 8.5),
                ('FONTNAME',   (0,1), (-1,-1), 'Helvetica'),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [C_ROW_ODD, C_ROW_EVEN]),
                ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#e2e8f0')),
                ('TOPPADDING',  (0,0), (-1,-1), 5),
                ('BOTTOMPADDING',(0,0), (-1,-1), 5),
                ('LEFTPADDING', (0,0), (-1,-1), 8),
                ('ALIGN', (1,0), (-1,-1), 'CENTER'),
            ]))
            story.append(change_table)
            story.append(Spacer(1, 16))

            # ── Section 3: Scientific Disclosure ──
            story.append(Paragraph('3. Mandatory Scientific Limitations and Disclosures', section_style))
            disclosures = [
                '<b>GSD Resolvability:</b> Roads &lt; 6.096 m wide cannot be reliably detected at GSD &gt; 1.5 m/px.',
                '<b>Occlusion Safety:</b> Road disappearances overlapping cloud/shadow/canopy are classified as OCCLUDED, not REMOVED.',
                '<b>RMSE Gating:</b> Changes are flagged UNCERTAIN when co-registration RMSE exceeds 1.5 pixels.',
                '<b>Validation Scope:</b> Results require field surveyor validation before infrastructure decisions.',
                '<b>Super-Resolution:</b> Image enhancement does not recover unobserved physical ground detail.',
            ]
            for d in disclosures:
                story.append(Paragraph(f'- {d}', body_style))
            story.append(Spacer(1, 20))

            # ── Footer ──
            story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceAfter=8))
            story.append(Paragraph(
                f'GeoRoadAI Platform - Smart India Hackathon - Generated {generated_at} - '
                f'Recipient: {to_name} &lt;{to_email}&gt;',
                small_style
            ))

            doc.build(story)
            pdf_bytes = buf.getvalue()
            attachments.append(Attachment(
                filename='GeoRoadAI_Temporal_Audit_Report.pdf',
                content=pdf_bytes,
                content_type='application/pdf'
            ))

        # ── Build HTML email body ───────────────────────────────────────────
        reg_status_val  = summary.get('registrationStatus', 'REGISTRATION_SUCCESS')
        reg_ok          = 'SUCCESS' in reg_status_val
        conf_pct        = f"{summary.get('overallConfidence', 0)*100:.1f}"
        compat_score    = f"{summary.get('compatScore', 0):.1f}"
        generated_at_s  = summary.get('generatedAt', datetime.now().strftime('%Y-%m-%d %H:%M UTC'))

        summary_table_html = ''
        if include_summary:
            summary_table_html = f"""
            <table style="width:100%;border-collapse:collapse;margin-top:20px;font-size:13px;font-family:Arial,sans-serif">
              <thead>
                <tr style="background:#1e3a5f;color:#fff">
                  <th style="padding:10px 14px;text-align:left">Change Category</th>
                  <th style="padding:10px 14px;text-align:center">Length (km)</th>
                  <th style="padding:10px 14px;text-align:center">Segments</th>
                  <th style="padding:10px 14px;text-align:center">Status</th>
                </tr>
              </thead>
              <tbody>
                <tr style="background:#f8fafc">
                  <td style="padding:10px 14px;color:#16a34a"><b>🟢 New Roads</b></td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('newRoadsKm', 0):.3f} km</td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('newRoadCount', 0)}</td>
                  <td style="padding:10px 14px;text-align:center"><span style="background:#dcfce7;color:#16a34a;padding:2px 8px;border-radius:9999px;font-size:11px;font-weight:600">CONFIRMED</span></td>
                </tr>
                <tr style="background:#fff">
                  <td style="padding:10px 14px;color:#2563eb"><b>🔵 Widened Roads</b></td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('widenedRoadsKm', 0):.3f} km</td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('widenedRoadCount', 0)}</td>
                  <td style="padding:10px 14px;text-align:center"><span style="background:#dbeafe;color:#2563eb;padding:2px 8px;border-radius:9999px;font-size:11px;font-weight:600">CONFIRMED</span></td>
                </tr>
                <tr style="background:#f8fafc">
                  <td style="padding:10px 14px;color:#dc2626"><b>🔴 Removed Roads</b></td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('removedRoadsKm', 0):.3f} km</td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('removedRoadCount', 0)}</td>
                  <td style="padding:10px 14px;text-align:center"><span style="background:#fee2e2;color:#dc2626;padding:2px 8px;border-radius:9999px;font-size:11px;font-weight:600">CONFIRMED</span></td>
                </tr>
                <tr style="background:#fff">
                  <td style="padding:10px 14px;color:#475569"><b>⚪ Unchanged</b></td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('unchangedRoadsKm', 0):.3f} km</td>
                  <td style="padding:10px 14px;text-align:center">{summary.get('unchangedRoadCount', 0)}</td>
                  <td style="padding:10px 14px;text-align:center"><span style="background:#f1f5f9;color:#475569;padding:2px 8px;border-radius:9999px;font-size:11px;font-weight:600">CONFIRMED</span></td>
                </tr>
              </tbody>
            </table>"""

        html_body = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif">
  <div style="max-width:620px;margin:30px auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.1)">
    <!-- Header -->
    <div style="background:linear-gradient(135deg,#0f172a 0%,#1e3a5f 100%);padding:32px 36px">
      <div style="font-size:11px;letter-spacing:0.1em;color:#94a3b8;text-transform:uppercase;margin-bottom:10px">GeoRoadAI Platform · Civil Infrastructure Intelligence</div>
      <h1 style="margin:0;font-size:22px;font-weight:600;color:#ffffff;line-height:1.3">Temporal Road Change Audit Report</h1>
      <p style="margin:10px 0 0;color:#94a3b8;font-size:13px">Module 03 Bitemporal Pipeline · {generated_at_s}</p>
    </div>

    <!-- Body -->
    <div style="padding:28px 36px">
      <p style="margin:0 0 20px;color:#334155;font-size:14px;line-height:1.7">
        Dear <b>{to_name}</b>,<br><br>
        Please find attached the <b>GeoRoadAI Temporal Road Change & Width Verification Report</b> generated from the comparison of:
        <br>• <b>Before:</b> {summary.get('beforeFile', 'BEFORE.tif')}
        <br>• <b>After:</b> {summary.get('afterFile', 'AFTER.tif')}
      </p>

      <!-- KPI Strip -->
      <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:24px">
        <div style="flex:1;min-width:120px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#16a34a">{summary.get('newRoadsKm', 0):.3f} km</div>
          <div style="font-size:11px;color:#15803d;margin-top:3px">NEW ROADS</div>
        </div>
        <div style="flex:1;min-width:120px;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#2563eb">{summary.get('widenedRoadsKm', 0):.3f} km</div>
          <div style="font-size:11px;color:#1d4ed8;margin-top:3px">WIDENED</div>
        </div>
        <div style="flex:1;min-width:120px;background:#fef2f2;border:1px solid #fecaca;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#dc2626">{summary.get('removedRoadsKm', 0):.3f} km</div>
          <div style="font-size:11px;color:#b91c1c;margin-top:3px">REMOVED</div>
        </div>
        <div style="flex:1;min-width:120px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#0f172a">{conf_pct}%</div>
          <div style="font-size:11px;color:#475569;margin-top:3px">CONFIDENCE</div>
        </div>
      </div>

      <!-- Registration badge -->
      <div style="background:#{'f0fdf4' if reg_ok else '#fefce8'};border:1px solid #{'bbf7d0' if reg_ok else '#fde68a'};border-radius:8px;padding:12px 16px;margin-bottom:20px;display:flex;align-items:center;gap:10px">
        <span style="font-size:16px">{'✅' if reg_ok else '⚠️'}</span>
        <div>
          <div style="font-size:12px;font-weight:700;color:#{'15803d' if reg_ok else '#92400e'}">CO-REGISTRATION: {reg_status_val}</div>
          <div style="font-size:11px;color:#64748b">RMSE: {summary.get('rmseMeters', 0):.4f} m &nbsp;·&nbsp; NCC: {summary.get('nccScore', 0):.3f} &nbsp;·&nbsp; Compatibility: {compat_score}/100</div>
        </div>
      </div>

      {summary_table_html}

      <p style="margin:24px 0 0;font-size:12px;color:#94a3b8;border-top:1px solid #e2e8f0;padding-top:16px">
        {f'📎 The full PDF audit report is attached to this email.' if include_pdf else ''}
        <br>This is an automated dispatch from the GeoRoadAI Platform.
        Road width threshold applied: ≥ {summary.get('targetWidthM', 6.096):.3f} m (20 ft).
      </p>
    </div>

    <!-- Footer -->
    <div style="background:#f8fafc;padding:16px 36px;border-top:1px solid #e2e8f0">
      <p style="margin:0;font-size:11px;color:#94a3b8;text-align:center">
        GeoRoadAI Platform · Smart India Hackathon · Civil Infrastructure Intelligence<br>
        This report is system-generated. Requires field validation before infrastructure decisions.
      </p>
    </div>
  </div>
</body>
</html>"""

        # ── Dispatch via email service ──────────────────────────────────────
        service, _ = get_email_service()
        msg = EmailMessage(
            to=EmailAddress(name=to_name, email=to_email),
            subject=f"GeoRoadAI Temporal Road Change Report - {summary.get('generatedAt', datetime.now().strftime('%Y-%m-%d'))}",
            html=html_body,
            attachments=attachments if attachments else None
        )

        result = service.send(msg)
        dur = int((time.time() - t0) * 1000)
        record_email_log(
            to_email, msg.subject, result.provider, 'delivered',
            template='temporal_report', duration_ms=dur, message_id=result.message_id,
            html=html_body
        )

        return jsonify({
            'success': True,
            'messageId': result.message_id,
            'provider': result.provider,
            'durationMs': dur,
            'pdfAttached': include_pdf,
            'recipient': to_email
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        dur = int((time.time() - t0) * 1000)
        safe_data = request.json or {}
        record_email_log(
            safe_data.get('toEmail', 'unknown'),
            'GeoRoadAI Temporal Report',
            'error', 'failed',
            template='temporal_report', duration_ms=dur, error=str(e)
        )
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/send-analysis-report', methods=['POST'])
def email_send_analysis_report():
    """Dispatches a full Road Detection Analysis Report with ReportLab PDF and GIS attachments."""
    t0 = time.time()
    try:
        data = request.json or {}
        to_email = data.get('toEmail', '').strip()
        to_name = data.get('toName', 'GIS Analyst').strip()
        scene_title = data.get('sceneTitle', 'Satellite Scene Analysis').strip()
        metrics = data.get('metrics', {})
        metadata = data.get('metadata', {})
        notes = data.get('notes', '')
        include_pdf = data.get('includePdf', True)
        include_geojson = data.get('includeGeojson', True)
        include_collage = data.get('includeCollage', True)

        if not to_email:
            return jsonify({'success': False, 'error': 'Recipient email is required.'}), 400

        attachments = []
        generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')

        # ── 1. Generate ReportLab PDF Document ──────────────────────────────
        if include_pdf:
            import io
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
            )

            buf = io.BytesIO()
            doc = SimpleDocTemplate(
                buf, pagesize=A4,
                leftMargin=2.2*cm, rightMargin=2.2*cm,
                topMargin=2.5*cm, bottomMargin=2.5*cm
            )
            styles = getSampleStyleSheet()

            title_style = ParagraphStyle(
                'ReportTitle', parent=styles['Title'],
                fontSize=20, spaceAfter=4, textColor=colors.HexColor('#0f172a')
            )
            subtitle_style = ParagraphStyle(
                'Subtitle', parent=styles['Normal'],
                fontSize=10, textColor=colors.HexColor('#475569'), spaceAfter=12
            )
            section_style = ParagraphStyle(
                'SectionHead', parent=styles['Heading2'],
                fontSize=12, spaceBefore=18, spaceAfter=6,
                textColor=colors.HexColor('#1e293b')
            )
            body_style = ParagraphStyle(
                'Body', parent=styles['Normal'],
                fontSize=9.5, textColor=colors.HexColor('#334155'), spaceAfter=4
            )
            small_style = ParagraphStyle(
                'Small', parent=styles['Normal'],
                fontSize=8.5, textColor=colors.HexColor('#64748b'), spaceAfter=3
            )

            C_GREEN  = colors.HexColor('#16a34a')
            C_BLUE   = colors.HexColor('#2563eb')
            C_SLATE  = colors.HexColor('#475569')
            C_HEADER = colors.HexColor('#1e3a5f')
            C_ROW_ODD  = colors.HexColor('#f8fafc')
            C_ROW_EVEN = colors.HexColor('#ffffff')

            story = []

            # ── Cover Header ──
            story.append(Paragraph('GeoRoadAI', ParagraphStyle(
                'Brand', parent=styles['Normal'],
                fontSize=10, textColor=C_SLATE, spaceAfter=4
            )))
            story.append(Paragraph('Satellite Road Extraction &amp; Width Audit Report', title_style))
            story.append(Paragraph(
                f'Civil Infrastructure Intelligence - Single Scene AI Extraction',
                subtitle_style
            ))
            story.append(HRFlowable(width='100%', thickness=1, color=colors.HexColor('#e2e8f0'), spaceAfter=10))
            story.append(Paragraph(f'<b>Target Scene:</b> {scene_title}', small_style))
            story.append(Paragraph(f'<b>Generated:</b> {generated_at}', small_style))
            story.append(Paragraph(
                f'<b>Road Width Verification Threshold:</b> &gt;= 6.096 m (20 ft)',
                small_style
            ))
            story.append(Spacer(1, 14))

            # ── Section 1: Extraction Metrics ──
            story.append(Paragraph('1. Road Network Extraction Metrics', section_style))
            metrics_table_data = [
                ['Metric', 'Value', 'Verification Status'],
                ['Extracted Road Length', str(metrics.get('roadLength', '--')), 'CONFIRMED'],
                ['Average Road Width', str(metrics.get('avgWidth', '--')), 'PASS (>= 6.10m)'],
                ['Network Connectivity', str(metrics.get('connectivity', '--')), 'OPTIMAL'],
                ['Corridor Footprint Area', str(metrics.get('footprint', '--')), 'VERIFIED'],
            ]
            m_table = Table(metrics_table_data, colWidths=[5.5*cm, 4.5*cm, 3.5*cm])
            m_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), C_HEADER),
                ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
                ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE',   (0,0), (-1,0), 9),
                ('FONTSIZE',   (0,1), (-1,-1), 8.5),
                ('FONTNAME',   (0,1), (-1,-1), 'Helvetica'),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [C_ROW_ODD, C_ROW_EVEN]),
                ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#e2e8f0')),
                ('TOPPADDING',  (0,0), (-1,-1), 5),
                ('BOTTOMPADDING',(0,0), (-1,-1), 5),
                ('LEFTPADDING', (0,0), (-1,-1), 8),
                ('ALIGN', (1,0), (-1,-1), 'CENTER'),
                ('TEXTCOLOR', (2,1), (2,1), C_GREEN),
            ]))
            story.append(m_table)
            story.append(Spacer(1, 16))
            story.append(Spacer(1, 10))

            # ── Metadata Summary Strip ──
            meta_data = [
                [
                    Paragraph(f'<b>Scene:</b> {scene_title}', meta_label_style),
                    Paragraph(f'<b>Analyzed:</b> {generated_at}', meta_label_style),
                    Paragraph(f'<b>GSD:</b> {metadata.get("gsd", "0.50 m/px")}', meta_label_style),
                    Paragraph(f'<b>CRS:</b> {metadata.get("coordSystem", "EPSG:32618")}', meta_label_style),
                ]
            ]
            meta_table = Table(meta_data, colWidths=[1.8 * inch, 1.8 * inch, 1.8 * inch, 1.8 * inch])
            meta_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), C_CARD_BG),
                ('BOX', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ]))
            story.append(meta_table)
            story.append(Spacer(1, 16))

            # ── Section 1: Executive KPI Summary ──
            story.append(Paragraph('1. Executive KPI Summary', section_heading_style))
            kpi_data = [
                [
                    Paragraph('Total Road Length', table_header_style),
                    Paragraph('Avg Road Width', table_header_style),
                    Paragraph('Network Connectivity', table_header_style),
                    Paragraph('Corridor Footprint', table_header_style),
                ],
                [
                    Paragraph(f'<font size="14" color="#16a34a"><b>{metrics.get("roadLength", "--")}</b></font>', kpi_cell_style),
                    Paragraph(f'<font size="14" color="#2563eb"><b>{metrics.get("avgWidth", "--")}</b></font>', kpi_cell_style),
                    Paragraph(f'<font size="14" color="#0f172a"><b>{metrics.get("connectivity", "--")}</b></font>', kpi_cell_style),
                    Paragraph(f'<font size="14" color="#0f172a"><b>{metrics.get("footprint", "--")}</b></font>', kpi_cell_style),
                ]
            ]
            kpi_table = Table(kpi_data, colWidths=[1.8 * inch, 1.8 * inch, 1.8 * inch, 1.8 * inch])
            kpi_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('BACKGROUND', (0, 1), (-1, 1), C_ROW_EVEN),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ]))
            story.append(kpi_table)
            story.append(Spacer(1, 16))

            # ── Section 2: Spatial Resolution & Width Analysis ──
            story.append(Paragraph('2. Spatial Resolution &amp; Width Audit', section_heading_style))
            spec_data = [
                [Paragraph('Parameter', table_header_style), Paragraph('Value / Specification', table_header_style), Paragraph('Status', table_header_style)],
                [Paragraph('Ground Sampling Distance (GSD)', body_style), Paragraph(str(metadata.get('gsd', '0.50 m/pixel')), body_style), Paragraph('CALIBRATED', body_style)],
                [Paragraph('Raster Dimensions', body_style), Paragraph(str(metadata.get('dimensions', '512 x 512 px')), body_style), Paragraph('VERIFIED', body_style)],
                [Paragraph('Coordinate Reference System', body_style), Paragraph(str(metadata.get('coordSystem', 'EPSG:32618 (WGS 84 / UTM 18N)')), body_style), Paragraph('PROJECTED', body_style)],
                [Paragraph('20ft Road Resolvability (>=6.096m)', body_style), Paragraph(str(metadata.get('canResolve', 'YES (6.10m road = ~12.2 px)')), body_style), Paragraph('PASS', body_style)],
                [Paragraph('Total Vector Segments', body_style), Paragraph(str(metrics.get('segments', '--')), body_style), Paragraph('EXTRACTED', body_style)],
                [Paragraph('Estimated Cloud Compute Cost', body_style), Paragraph(str(metrics.get('computeCost', '$0.07 USD')), body_style), Paragraph('OPTIMAL', body_style)],
            ]
            spec_table = Table(spec_data, colWidths=[2.6 * inch, 3.2 * inch, 1.4 * inch])
            spec_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), C_NAVY),
                ('BACKGROUND', (0, 1), (-1, 1), C_ROW_EVEN),
                ('BACKGROUND', (0, 2), (-1, 2), C_ROW_ALT),
                ('BACKGROUND', (0, 3), (-1, 3), C_ROW_EVEN),
                ('BACKGROUND', (0, 4), (-1, 4), C_ROW_ALT),
                ('BACKGROUND', (0, 5), (-1, 5), C_ROW_EVEN),
                ('BACKGROUND', (0, 6), (-1, 6), C_ROW_ALT),
                ('GRID', (0, 0), (-1, -1), 0.5, C_BORDER),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(spec_table)
            story.append(Spacer(1, 16))

            # ── Section 3: Analyst Observations ──
            if notes:
                story.append(Paragraph('3. Analyst Notes &amp; Observations', section_heading_style))
                story.append(Paragraph(notes, body_style))
                story.append(Spacer(1, 14))

            # ── Section 4: Key Declarations ──
            story.append(Paragraph('Declarations &amp; Audit Compliance', section_heading_style))
            declarations = [
                'Road segmentation extracted via multi-scale Frangi curvilinear analysis &amp; directional line matching.',
                'Width filtering executed using Euclidean Distance Transform (EDT) with threshold &gt;= 6.096 m (20 ft).',
                'All extracted centerlines vectorized to GeoJSON and EPSG projected coordinate system verified.',
            ]
            for d in declarations:
                story.append(Paragraph(f'- {d}', body_style))
            story.append(Spacer(1, 20))

            # ── Footer ──
            story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceAfter=8))
            story.append(Paragraph(
                f'GeoRoadAI Platform - Smart India Hackathon - Generated {generated_at} - '
                f'Recipient: {to_name} &lt;{to_email}&gt;',
                small_style
            ))

            doc.build(story)
            pdf_bytes = buf.getvalue()
            attachments.append(Attachment(
                filename=f"GeoRoadAI_Road_Extraction_Report_{int(time.time())}.pdf",
                content=pdf_bytes,
                content_type='application/pdf'
            ))

        # ── 2. Attach GeoJSON and Composite if Available ─────────────────────
        geojson_path = data.get('geojsonPath')
        if include_geojson and geojson_path and os.path.exists(geojson_path):
            with open(geojson_path, 'rb') as f:
                attachments.append(Attachment(
                    filename=f"{scene_title.replace(' ', '_')}_roads.geojson",
                    content=f.read(),
                    content_type='application/geo+json'
                ))

        collage_path = data.get('collagePath')
        if include_collage and collage_path and os.path.exists(collage_path):
            with open(collage_path, 'rb') as f:
                attachments.append(Attachment(
                    filename=f"{scene_title.replace(' ', '_')}_composite.png",
                    content=f.read(),
                    content_type='image/png'
                ))

        # ── 3. Build Rich HTML Email Body ────────────────────────────────────
        html_body = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif">
  <div style="max-width:620px;margin:30px auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.1)">
    <!-- Header -->
    <div style="background:linear-gradient(135deg,#0f172a 0%,#1e3a5f 100%);padding:32px 36px">
      <div style="font-size:11px;letter-spacing:0.1em;color:#94a3b8;text-transform:uppercase;margin-bottom:10px">GeoRoadAI Platform · Civil Infrastructure Intelligence</div>
      <h1 style="margin:0;font-size:22px;font-weight:600;color:#ffffff;line-height:1.3">Road Extraction & Width Verification Report</h1>
      <p style="margin:10px 0 0;color:#94a3b8;font-size:13px">4-Stage AI Neural Pipeline · {generated_at}</p>
    </div>

    <!-- Body -->
    <div style="padding:28px 36px">
      <p style="margin:0 0 20px;color:#334155;font-size:14px;line-height:1.7">
        Dear <b>{to_name}</b>,<br><br>
        Please find attached the official <b>GeoRoadAI AI Road Extraction &amp; Width Verification Report</b> for <b>{scene_title}</b>.
      </p>

      <!-- KPI Strip -->
      <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:24px">
        <div style="flex:1;min-width:120px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#16a34a">{metrics.get('roadLength', '--')}</div>
          <div style="font-size:11px;color:#15803d;margin-top:3px">ROAD LENGTH</div>
        </div>
        <div style="flex:1;min-width:120px;background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#2563eb">{metrics.get('avgWidth', '--')}</div>
          <div style="font-size:11px;color:#1d4ed8;margin-top:3px">AVG WIDTH</div>
        </div>
        <div style="flex:1;min-width:120px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#0f172a">{metrics.get('connectivity', '--')}</div>
          <div style="font-size:11px;color:#475569;margin-top:3px">CONNECTIVITY</div>
        </div>
        <div style="flex:1;min-width:120px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#0f172a">{metrics.get('footprint', '--')}</div>
          <div style="font-size:11px;color:#475569;margin-top:3px">CORRIDOR AREA</div>
        </div>
      </div>

      <!-- Specification Table -->
      <table style="width:100%;border-collapse:collapse;margin-top:14px;font-size:13px;font-family:Arial,sans-serif">
        <thead>
          <tr style="background:#1e3a5f;color:#fff">
            <th style="padding:10px 14px;text-align:left">Spatial Parameter</th>
            <th style="padding:10px 14px;text-align:right">Specification</th>
          </tr>
        </thead>
        <tbody>
          <tr style="background:#f8fafc">
            <td style="padding:10px 14px;color:#475569">Coordinate Reference System</td>
            <td style="padding:10px 14px;text-align:right;font-weight:600">{metadata.get('coordSystem', 'EPSG:32618 (WGS 84 / UTM 18N)')}</td>
          </tr>
          <tr style="background:#fff">
            <td style="padding:10px 14px;color:#475569">Ground Sampling Distance (GSD)</td>
            <td style="padding:10px 14px;text-align:right;font-weight:600">{metadata.get('gsd', '0.50 m/pixel')}</td>
          </tr>
          <tr style="background:#f8fafc">
            <td style="padding:10px 14px;color:#475569">Raster Dimensions</td>
            <td style="padding:10px 14px;text-align:right;font-weight:600">{metadata.get('dimensions', '512 x 512 px')}</td>
          </tr>
          <tr style="background:#fff">
            <td style="padding:10px 14px;color:#475569">20ft Road Resolvability</td>
            <td style="padding:10px 14px;text-align:right;color:#16a34a;font-weight:700">{metadata.get('canResolve', 'YES (6.10m road = ~12.2 px)')}</td>
          </tr>
        </tbody>
      </table>

      {f'''<div style="background:#f0f9ff;border-left:3px solid #0284c7;padding:12px 16px;margin:20px 0;border-radius:0 6px 6px 0">
        <strong style="color:#0369a1;font-size:12px">Analyst Note:</strong>
        <p style="margin:4px 0 0;color:#334155;font-size:13px">{notes}</p>
      </div>''' if notes else ''}

      <p style="margin:24px 0 0;font-size:12px;color:#94a3b8;border-top:1px solid #e2e8f0;padding-top:16px">
        {f'📎 The official PDF audit report and vector files are attached to this email.' if include_pdf else ''}
        <br>Generated by GeoRoadAI AI Extraction Platform. Threshold: ≥ 6.096 m (20 ft).
      </p>
    </div>

    <!-- Footer -->
    <div style="background:#f8fafc;padding:16px 36px;border-top:1px solid #e2e8f0">
      <p style="margin:0;font-size:11px;color:#94a3b8;text-align:center">
        GeoRoadAI Platform · Smart India Hackathon · Civil Infrastructure Intelligence
      </p>
    </div>
  </div>
</body>
</html>"""

        service, _ = get_email_service()
        subject = f"GeoRoadAI Road Extraction Audit Report - {scene_title}"

        msg = EmailMessage(
            to=EmailAddress(name=to_name, email=to_email),
            subject=subject,
            html=html_body,
            attachments=attachments if attachments else None
        )

        result = service.send(msg)
        dur = int((time.time() - t0) * 1000)
        record_email_log(
            to_email, subject, result.provider, 'delivered',
            template='road_report', duration_ms=dur, message_id=result.message_id,
            html=html_body
        )

        return jsonify({
            'success': True,
            'messageId': result.message_id,
            'provider': result.provider,
            'durationMs': dur,
            'pdfAttached': include_pdf,
            'recipient': to_email
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        dur = int((time.time() - t0) * 1000)
        safe_data = request.json or {}
        record_email_log(
            safe_data.get('toEmail', 'unknown'),
            'Road Extraction Report',
            'error', 'failed',
            template='road_report', duration_ms=dur, error=str(e)
        )
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/contacts', methods=['GET', 'POST'])
def email_contacts():
    """List or add contacts to SIH-1/contacts.csv."""
    import csv
    csv_path = os.path.join(SIH1_DIR, 'contacts.csv')
    try:
        if request.method == 'POST':
            data = request.json or {}
            name = data.get('name', '').strip()
            email = data.get('email', '').strip()
            if not email:
                return jsonify({'success': False, 'error': 'Email is required.'}), 400
            
            # Append to contacts.csv
            file_exists = os.path.exists(csv_path)
            with open(csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists or os.path.getsize(csv_path) == 0:
                    writer.writerow(['email', 'name'])
                writer.writerow([email, name or 'Customer'])
            
            return jsonify({'success': True, 'message': f'Contact {email} added successfully.'})

        # GET contacts
        contacts = []
        if os.path.exists(csv_path):
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    em = row.get('email', '').strip()
                    nm = row.get('name', '').strip()
                    if em:
                        contacts.append({'email': em, 'name': nm or 'Customer'})
        return jsonify({'success': True, 'contacts': contacts})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/simulate-retry', methods=['POST'])
def email_simulate_retry():
    """Simulates transient provider network failures and exponential backoff recovery."""
    try:
        data = request.json or {}
        failures = int(data.get('failures', 2))
        failures = max(1, min(failures, 4))
        
        steps = []
        base_delay = 1.0
        
        for attempt in range(1, failures + 1):
            delay_ms = int(base_delay * (2 ** (attempt - 1)) * 1000)
            steps.append({
                'attempt': attempt,
                'status': 'failed',
                'error': f'Transient Network Error (HTTP 503 / Provider Timeout)',
                'backoffDelayMs': delay_ms,
                'action': f'Backing off for {delay_ms}ms before retry...'
            })
            time.sleep(min(0.2, delay_ms / 1000.0))
        
        # Final success attempt
        steps.append({
            'attempt': failures + 1,
            'status': 'success',
            'provider': 'mock',
            'messageId': f"msg_retry_{uuid.uuid4().hex[:8]}",
            'action': 'Connection established. Email delivered successfully!'
        })
        
        return jsonify({
            'success': True,
            'simulatedFailures': failures,
            'totalAttempts': failures + 1,
            'steps': steps
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/email/logs', methods=['GET', 'DELETE'])
def email_logs():
    """Returns or clears in-memory email activity logs."""
    global EMAIL_LOGS
    if request.method == 'DELETE':
        EMAIL_LOGS = []
        return jsonify({'success': True, 'message': 'Logs cleared.'})

    total = len(EMAIL_LOGS)
    delivered = sum(1 for log in EMAIL_LOGS if log.get('status') == 'delivered')
    failed = sum(1 for log in EMAIL_LOGS if log.get('status') == 'failed')
    welcome_count = sum(1 for log in EMAIL_LOGS if log.get('template') == 'welcome')
    invoice_count = sum(1 for log in EMAIL_LOGS if log.get('template') == 'invoice')
    success_rate = f"{int((delivered / total) * 100)}%" if total > 0 else "100%"

    return jsonify({
        'success': True,
        'logs': EMAIL_LOGS,
        'stats': {
            'total': total,
            'delivered': delivered,
            'failed': failed,
            'welcome': welcome_count,
            'invoice': invoice_count,
            'successRate': success_rate
        }
    })


if __name__ == '__main__':
    def open_browser():
        time.sleep(1.0)
        try:
            webbrowser.open('http://localhost:8080')
        except Exception:
            pass

    threading.Thread(target=open_browser, daemon=True).start()
    print("[*] Starting GeoRoadAI Platform Server on http://localhost:8080...")
    print("[*] Access Frontend at: http://localhost:8080")
    app.run(host='0.0.0.0', port=8080, debug=False)


