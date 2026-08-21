/**
 * Modular Email Service — Frontend Application Logic (email.js)
 * Clean Architecture · Modal Dialogs · 3-Tab Dashboard · Telemetry
 */

class ModularEmailApp {
  constructor() {
    this.allLogs = [];
    this.contactsList = [];

    this.initDotGridCanvas();
    this.initTheme();
    this.initElements();
    this.initEventListeners();
    this.checkHealth();
    this.loadSettings();
    this.loadLogs();
  }

  /* ── Light / Dark Mode System ── */
  initTheme() {
    const STORAGE_KEY = 'road_theme';
    const savedTheme = localStorage.getItem(STORAGE_KEY) || 'dark';
    this.themeToggleBtn = document.getElementById('themeToggleBtn');
    this.setTheme(savedTheme);

    if (this.themeToggleBtn) {
      this.themeToggleBtn.addEventListener('click', () => {
        const isLight = document.body.classList.contains('light-theme');
        this.setTheme(isLight ? 'dark' : 'light');
      });
    }
  }

  setTheme(theme) {
    const STORAGE_KEY = 'road_theme';
    if (theme === 'light') {
      document.body.classList.remove('dark-theme');
      document.body.classList.add('light-theme');
      localStorage.setItem(STORAGE_KEY, 'light');
      this.renderThemeIcon('light');
    } else {
      document.body.classList.remove('light-theme');
      document.body.classList.add('dark-theme');
      localStorage.setItem(STORAGE_KEY, 'dark');
      this.renderThemeIcon('dark');
    }
  }

  renderThemeIcon(theme) {
    if (!this.themeToggleBtn) return;
    if (theme === 'light') {
      this.themeToggleBtn.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
        </svg>
      `;
      this.themeToggleBtn.title = "Switch to Dark Mode";
    } else {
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

  /* ── Element References ── */
  initElements() {
    // Nav & Status
    this.healthStatusDot = document.getElementById('healthStatusDot');
    this.healthStatusText = document.getElementById('healthStatusText');
    this.btnHealthCheck = document.getElementById('btnHealthCheck');

    // Action Pills & Modals
    this.pillBtns = document.querySelectorAll('.pill-btn');
    this.modalOverlays = document.querySelectorAll('.modal-overlay');
    this.closeButtons = document.querySelectorAll('.btn-close-modal');

    // 1. Welcome Form
    this.welcomeName = document.getElementById('welcomeName');
    this.welcomeEmail = document.getElementById('welcomeEmail');
    this.btnSendWelcome = document.getElementById('btnSendWelcome');
    this.spinnerWelcome = document.getElementById('spinnerWelcome');
    this.alertBoxWelcome = document.getElementById('alertBoxWelcome');
    this.alertTitleWelcome = document.getElementById('alertTitleWelcome');
    this.alertMsgWelcome = document.getElementById('alertMsgWelcome');

    // 2. Invoice Form
    this.invoiceEmail = document.getElementById('invoiceEmail');
    this.invoiceCc = document.getElementById('invoiceCc');
    this.invoiceCustomerName = document.getElementById('invoiceCustomerName');
    this.invoiceNumber = document.getElementById('invoiceNumber');
    this.invoiceDescription = document.getElementById('invoiceDescription');
    this.invoiceAmount = document.getElementById('invoiceAmount');
    this.btnSendInvoice = document.getElementById('btnSendInvoice');
    this.spinnerInvoice = document.getElementById('spinnerInvoice');
    this.alertBoxInvoice = document.getElementById('alertBoxInvoice');
    this.alertTitleInvoice = document.getElementById('alertTitleInvoice');
    this.alertMsgInvoice = document.getElementById('alertMsgInvoice');

    // 3. Custom Form
    this.customTo = document.getElementById('customTo');
    this.customSubject = document.getElementById('customSubject');
    this.customBody = document.getElementById('customBody');
    this.btnSendCustom = document.getElementById('btnSendCustom');
    this.spinnerCustom = document.getElementById('spinnerCustom');
    this.alertBoxCustom = document.getElementById('alertBoxCustom');
    this.alertTitleCustom = document.getElementById('alertTitleCustom');
    this.alertMsgCustom = document.getElementById('alertMsgCustom');

    // 4. Batch Form (Image 1)
    this.batchSubject = document.getElementById('batchSubject');
    this.batchMessage = document.getElementById('batchMessage');
    this.btnExecuteBatch = document.getElementById('btnExecuteBatch');
    this.spinnerBatch = document.getElementById('spinnerBatch');
    this.alertBoxBatch = document.getElementById('alertBoxBatch');
    this.alertTitleBatch = document.getElementById('alertTitleBatch');
    this.alertMsgBatch = document.getElementById('alertMsgBatch');

    // 5. Dashboard (Images 2, 3, 4)
    this.dashTabBtns = document.querySelectorAll('.dash-tab-btn');
    this.dashTabPanes = document.querySelectorAll('.dashboard-tab-pane');
    
    // Tab 1: Email Log
    this.statTotalSent = document.getElementById('statTotalSent');
    this.statWelcomeSent = document.getElementById('statWelcomeSent');
    this.statInvoiceSent = document.getElementById('statInvoiceSent');
    this.btnClearLogs = document.getElementById('btnClearLogs');
    this.dashboardEmptyMsg = document.getElementById('dashboardEmptyMsg');
    this.dashboardLogsScrollBox = document.getElementById('dashboardLogsScrollBox');
    this.logsTableBody = document.getElementById('logsTableBody');

    // Tab 2: Contacts
    this.contactNameInput = document.getElementById('contactNameInput');
    this.contactEmailInput = document.getElementById('contactEmailInput');
    this.btnAddContact = document.getElementById('btnAddContact');
    this.contactsLoadingText = document.getElementById('contactsLoadingText');
    this.contactsTableBox = document.getElementById('contactsTableBox');
    this.contactsTableBody = document.getElementById('contactsTableBody');

    // Tab 3: Retry Simulator
    this.retryFailuresInput = document.getElementById('retryFailuresInput');
    this.btnRunRetrySim = document.getElementById('btnRunRetrySim');
    this.spinnerRetry = document.getElementById('spinnerRetry');
    this.retryLogBox = document.getElementById('retryLogBox');

    // 6. Settings (Image 5)
    this.settingsProviderSelect = document.getElementById('settingsProviderSelect');
    this.boxSmtpConfig = document.getElementById('boxSmtpConfig');
    this.smtpHost = document.getElementById('smtpHost');
    this.smtpPort = document.getElementById('smtpPort');
    this.smtpUser = document.getElementById('smtpUser');
    this.smtpPass = document.getElementById('smtpPass');
    this.btnSaveConfig = document.getElementById('btnSaveConfig');
    this.spinnerSaveConfig = document.getElementById('spinnerSaveConfig');
    this.alertBoxSettings = document.getElementById('alertBoxSettings');
    this.alertTitleSettings = document.getElementById('alertTitleSettings');
    this.alertMsgSettings = document.getElementById('alertMsgSettings');

    // 7. Inspector Modal
    this.modalInspect = document.getElementById('modalInspect');
    this.modalInspectSubject = document.getElementById('modalInspectSubject');
    this.modalInspectMeta = document.getElementById('modalInspectMeta');
    this.iframeInspect = document.getElementById('iframeInspect');
  }

  /* ── Event Listeners ── */
  initEventListeners() {
    // Open Modals on Pill Clicks
    this.pillBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        const modalId = btn.getAttribute('data-modal');
        this.openModal(modalId);
      });
    });

    // Close Modals on Close Button Clicks
    this.closeButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        const modalId = btn.getAttribute('data-close');
        this.closeModal(modalId);
      });
    });

    // Close Modals on Overlay Click
    this.modalOverlays.forEach(overlay => {
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
          overlay.classList.add('hidden');
        }
      });
    });

    // Escape Key Listener
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        this.modalOverlays.forEach(overlay => overlay.classList.add('hidden'));
      }
    });

    // Health check click
    if (this.btnHealthCheck) {
      this.btnHealthCheck.addEventListener('click', () => this.checkHealth(true));
    }

    // 1. Send Welcome
    if (this.btnSendWelcome) {
      this.btnSendWelcome.addEventListener('click', () => this.sendWelcome());
    }

    // 2. Send Invoice
    if (this.btnSendInvoice) {
      this.btnSendInvoice.addEventListener('click', () => this.sendInvoice());
    }

    // 3. Send Custom
    if (this.btnSendCustom) {
      this.btnSendCustom.addEventListener('click', () => this.sendCustom());
    }

    // 4. Batch Send
    if (this.btnExecuteBatch) {
      this.btnExecuteBatch.addEventListener('click', () => this.executeBatch());
    }

    // 5. Dashboard Tabs Switching
    this.dashTabBtns.forEach(tabBtn => {
      tabBtn.addEventListener('click', () => {
        this.dashTabBtns.forEach(b => b.classList.remove('active'));
        this.dashTabPanes.forEach(p => p.classList.add('hidden'));

        tabBtn.classList.add('active');
        const targetId = tabBtn.getAttribute('data-tab');
        const targetPane = document.getElementById(targetId);
        if (targetPane) targetPane.classList.remove('hidden');

        if (targetId === 'tabContacts') this.loadContacts();
        if (targetId === 'tabEmailLog') this.loadLogs();
      });
    });

    // Clear Logs
    if (this.btnClearLogs) {
      this.btnClearLogs.addEventListener('click', () => this.clearLogs());
    }

    // Add Contact
    if (this.btnAddContact) {
      this.btnAddContact.addEventListener('click', () => this.addContact());
    }

    // Run Retry Simulation
    if (this.btnRunRetrySim) {
      this.btnRunRetrySim.addEventListener('click', () => this.runRetrySimulation());
    }

    // 6. Settings Provider Change
    if (this.settingsProviderSelect) {
      this.settingsProviderSelect.addEventListener('change', (e) => {
        if (e.target.value === 'smtp') {
          this.boxSmtpConfig.classList.remove('hidden');
        } else {
          this.boxSmtpConfig.classList.add('hidden');
        }
      });
    }

    // Save Settings
    if (this.btnSaveConfig) {
      this.btnSaveConfig.addEventListener('click', () => this.saveConfig());
    }
  }

  /* ── Modal Control ── */
  openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    
    // Clear previous in-modal alerts
    const alerts = modal.querySelectorAll('.modal-alert-box');
    alerts.forEach(a => a.classList.add('hidden'));

    modal.classList.remove('hidden');

    if (modalId === 'modalDashboard') {
      this.loadLogs();
      this.loadContacts();
    }
  }

  closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.add('hidden');
  }

  setModalAlert(box, titleElem, msgElem, type, title, message) {
    if (!box) return;
    box.className = `modal-alert-box ${type}`;
    if (titleElem) titleElem.textContent = title;
    if (msgElem) msgElem.textContent = message;
    box.classList.remove('hidden');
  }

  /* ── Health Check ── */
  async checkHealth(showToast = false) {
    try {
      this.healthStatusText.textContent = 'Verifying...';
      const res = await fetch('/api/email/health');
      const data = await res.json();

      if (data.success && data.online) {
        this.healthStatusDot.className = 'status-dot online status-pulse';
        const providerTag = data.provider ? data.provider.toUpperCase() : 'ONLINE';
        this.healthStatusText.textContent = `Backend online (${providerTag})`;
        if (showToast) this.showToast(`Provider [${providerTag}] is online & verified!`, 'success');
      } else {
        this.healthStatusDot.className = 'status-dot offline';
        this.healthStatusText.textContent = `Backend offline (${data.provider || 'error'})`;
        if (showToast) this.showToast(`Provider offline: ${data.error || 'Connection failed'}`, 'error');
      }
    } catch (e) {
      this.healthStatusDot.className = 'status-dot offline';
      this.healthStatusText.textContent = 'Backend offline';
      if (showToast) this.showToast('Server unreachable. Is the backend running?', 'error');
    }
  }

  /* ── 1. Send Welcome Email ── */
  async sendWelcome() {
    const email = this.welcomeEmail.value.trim();
    const name = this.welcomeName.value.trim() || 'Alice Johnson';

    if (!email) {
      this.setModalAlert(this.alertBoxWelcome, this.alertTitleWelcome, this.alertMsgWelcome, 'error', 'ERROR', 'Please enter a valid recipient email address.');
      return;
    }

    this.spinnerWelcome.classList.remove('hidden');
    this.btnSendWelcome.disabled = true;
    if (this.alertBoxWelcome) this.alertBoxWelcome.classList.add('hidden');

    try {
      const res = await fetch('/api/email/send-welcome', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email,
          name: name,
          appName: 'GeoRoadAI Platform',
          companyName: 'GeoRoadAI Technologies',
          activationUrl: 'https://example.com/activate?token=usr_live_8829'
        })
      });
      const data = await res.json();

      if (data.success) {
        this.setModalAlert(this.alertBoxWelcome, this.alertTitleWelcome, this.alertMsgWelcome, 'success', 'SUCCESS', `Welcome email sent to ${email} (Message ID: ${data.messageId}) via [${data.provider.toUpperCase()}]`);
        this.showToast(`✔ Welcome email delivered to ${email}`, 'success');
        this.loadLogs();
      } else {
        this.setModalAlert(this.alertBoxWelcome, this.alertTitleWelcome, this.alertMsgWelcome, 'error', 'ERROR', data.error || 'Failed to dispatch email.');
      }
    } catch (e) {
      this.setModalAlert(this.alertBoxWelcome, this.alertTitleWelcome, this.alertMsgWelcome, 'error', 'ERROR', 'Server unreachable. Is the backend running?');
    } finally {
      this.spinnerWelcome.classList.add('hidden');
      this.btnSendWelcome.disabled = false;
    }
  }

  /* ── 2. Send Invoice Email ── */
  async sendInvoice() {
    const email = this.invoiceEmail.value.trim();
    const customerName = this.invoiceCustomerName.value.trim() || 'Acme Corp Ltd.';
    const invoiceNumber = this.invoiceNumber.value.trim() || 'INV-2026-001';
    const description = this.invoiceDescription.value.trim() || 'Service Fee';
    const amount = this.invoiceAmount.value.trim() || '99.00';
    const cc = this.invoiceCc.value.trim();

    if (!email) {
      this.setModalAlert(this.alertBoxInvoice, this.alertTitleInvoice, this.alertMsgInvoice, 'error', 'ERROR', 'Please enter a valid recipient email address.');
      return;
    }

    this.spinnerInvoice.classList.remove('hidden');
    this.btnSendInvoice.disabled = true;
    if (this.alertBoxInvoice) this.alertBoxInvoice.classList.add('hidden');

    try {
      const res = await fetch('/api/email/send-invoice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email,
          customerName: customerName,
          invoiceNumber: invoiceNumber,
          amount: amount,
          cc: cc || null,
          items: [
            { description: description, quantity: 1, amount: amount }
          ]
        })
      });
      const data = await res.json();

      if (data.success) {
        this.setModalAlert(this.alertBoxInvoice, this.alertTitleInvoice, this.alertMsgInvoice, 'success', 'SUCCESS', `Invoice receipt ${invoiceNumber} sent to ${email} (Message ID: ${data.messageId})`);
        this.showToast(`✔ Invoice receipt delivered to ${email}`, 'success');
        this.loadLogs();
      } else {
        this.setModalAlert(this.alertBoxInvoice, this.alertTitleInvoice, this.alertMsgInvoice, 'error', 'ERROR', data.error || 'Failed to dispatch invoice.');
      }
    } catch (e) {
      this.setModalAlert(this.alertBoxInvoice, this.alertTitleInvoice, this.alertMsgInvoice, 'error', 'ERROR', 'Server unreachable. Is the backend running?');
    } finally {
      this.spinnerInvoice.classList.add('hidden');
      this.btnSendInvoice.disabled = false;
    }
  }

  /* ── 3. Send Custom Email ── */
  async sendCustom() {
    const to = this.customTo.value.trim();
    const subject = this.customSubject.value.trim() || 'Notification from Email Service';
    const body = this.customBody.value.trim() || 'Write your message here...';

    if (!to) {
      this.setModalAlert(this.alertBoxCustom, this.alertTitleCustom, this.alertMsgCustom, 'error', 'ERROR', 'Please enter at least one recipient email.');
      return;
    }

    this.spinnerCustom.classList.remove('hidden');
    this.btnSendCustom.disabled = true;
    if (this.alertBoxCustom) this.alertBoxCustom.classList.add('hidden');

    try {
      const res = await fetch('/api/email/send-custom', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          to: to.split(',').map(s => s.trim()).filter(Boolean),
          subject: subject,
          html: `<div style="background:#0f172a; padding:20px; border-radius:8px; color:#f8fafc; font-family:sans-serif;"><p>${body.replace(/\n/g, '<br/>')}</p></div>`,
          text: body
        })
      });
      const data = await res.json();

      if (data.success) {
        this.setModalAlert(this.alertBoxCustom, this.alertTitleCustom, this.alertMsgCustom, 'success', 'SUCCESS', `Custom email sent to ${to} (Message ID: ${data.messageId})`);
        this.showToast(`✔ Email sent successfully to ${to}`, 'success');
        this.loadLogs();
      } else {
        this.setModalAlert(this.alertBoxCustom, this.alertTitleCustom, this.alertMsgCustom, 'error', 'ERROR', data.error || 'Failed to send email.');
      }
    } catch (e) {
      this.setModalAlert(this.alertBoxCustom, this.alertTitleCustom, this.alertMsgCustom, 'error', 'ERROR', 'Server unreachable. Is the backend running?');
    } finally {
      this.spinnerCustom.classList.add('hidden');
      this.btnSendCustom.disabled = false;
    }
  }

  /* ── 4. Batch Send (Image 1) ── */
  async executeBatch() {
    const subject = this.batchSubject.value.trim() || 'Update from Modular Email Service';
    const message = this.batchMessage.value.trim() || 'Hello from the Modular Email Service batch runner.';

    this.spinnerBatch.classList.remove('hidden');
    this.btnExecuteBatch.disabled = true;
    if (this.alertBoxBatch) this.alertBoxBatch.classList.add('hidden');

    try {
      // First fetch contacts from contacts.csv
      const cRes = await fetch('/api/email/contacts');
      const cData = await cRes.json();
      const contacts = (cData.contacts && cData.contacts.length > 0) ? cData.contacts : [
        { email: 'rudramistry075@gmail.com', name: 'Rudra' },
        { email: 'aryanmistry46@gmail.com', name: 'Aryan' },
        { email: 'ohhyahoo7777@gmail.com', name: 'Prit' }
      ];

      const res = await fetch('/api/email/send-batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          recipients: contacts,
          subject: subject,
          template: 'welcome',
          delaySeconds: 0.3
        })
      });
      const data = await res.json();

      if (data.success) {
        this.setModalAlert(this.alertBoxBatch, this.alertTitleBatch, this.alertMsgBatch, 'success', 'SUCCESS', `Dispatched batch email to all ${data.total} contacts from contacts.csv (${data.sent} sent, ${data.failed} failed).`);
        this.showToast(`✔ Batch sent to ${data.sent} contacts!`, 'success');
        this.loadLogs();
      } else {
        this.setModalAlert(this.alertBoxBatch, this.alertTitleBatch, this.alertMsgBatch, 'error', 'ERROR', data.error || 'Batch dispatch failed.');
      }
    } catch (e) {
      this.setModalAlert(this.alertBoxBatch, this.alertTitleBatch, this.alertMsgBatch, 'error', 'ERROR', 'Server unreachable. Is the backend running?');
    } finally {
      this.spinnerBatch.classList.add('hidden');
      this.btnExecuteBatch.disabled = false;
    }
  }

  /* ── 5. Dashboard & Logs (Images 2, 3, 4) ── */
  async loadLogs() {
    try {
      const res = await fetch('/api/email/logs');
      const data = await res.json();
      if (data.success) {
        this.allLogs = data.logs || [];
        if (this.statTotalSent) this.statTotalSent.textContent = data.stats.total || 0;
        if (this.statWelcomeSent) this.statWelcomeSent.textContent = data.stats.welcome || 0;
        if (this.statInvoiceSent) this.statInvoiceSent.textContent = data.stats.invoice || 0;

        if (this.allLogs.length === 0) {
          if (this.dashboardEmptyMsg) this.dashboardEmptyMsg.classList.remove('hidden');
          if (this.dashboardLogsScrollBox) this.dashboardLogsScrollBox.classList.add('hidden');
        } else {
          if (this.dashboardEmptyMsg) this.dashboardEmptyMsg.classList.add('hidden');
          if (this.dashboardLogsScrollBox) this.dashboardLogsScrollBox.classList.remove('hidden');
          this.renderLogsTable();
        }
      }
    } catch (e) {
      console.warn('Failed to load logs:', e);
    }
  }

  renderLogsTable() {
    if (!this.logsTableBody) return;
    this.logsTableBody.innerHTML = '';

    this.allLogs.forEach(log => {
      const tr = document.createElement('tr');
      const badgeClass = log.status === 'delivered' ? 'delivered' : 'failed';
      tr.innerHTML = `
        <td><small style="color:var(--text-muted);">${log.timestamp ? log.timestamp.split(' ')[1] : ''}</small></td>
        <td><strong>${log.recipient}</strong></td>
        <td>${log.subject}</td>
        <td><code>${log.provider.toUpperCase()}</code></td>
        <td><span class="tag-badge ${badgeClass}">${log.status}</span></td>
        <td><button type="button" class="btn-table-action" onclick="window.modularEmailApp.openInspect('${log.id}')">View</button></td>
      `;
      this.logsTableBody.appendChild(tr);
    });
  }

  async clearLogs() {
    try {
      await fetch('/api/email/logs', { method: 'DELETE' });
      this.allLogs = [];
      if (this.statTotalSent) this.statTotalSent.textContent = '0';
      if (this.statWelcomeSent) this.statWelcomeSent.textContent = '0';
      if (this.statInvoiceSent) this.statInvoiceSent.textContent = '0';
      if (this.dashboardEmptyMsg) this.dashboardEmptyMsg.classList.remove('hidden');
      if (this.dashboardLogsScrollBox) this.dashboardLogsScrollBox.classList.add('hidden');
      this.showToast('Email logs cleared.', 'info');
    } catch (e) {
      this.showToast('Failed to clear logs.', 'error');
    }
  }

  /* ── Tab 2: Contacts ── */
  async loadContacts() {
    if (!this.contactsLoadingText) return;
    this.contactsLoadingText.classList.remove('hidden');
    this.contactsTableBox.classList.add('hidden');

    try {
      const res = await fetch('/api/email/contacts');
      const data = await res.json();
      if (data.success) {
        this.contactsList = data.contacts || [];
        this.renderContactsTable();
      }
    } catch (e) {
      this.contactsLoadingText.textContent = 'Could not load contacts.';
    }
  }

  renderContactsTable() {
    if (!this.contactsTableBody) return;
    this.contactsTableBody.innerHTML = '';

    if (this.contactsList.length === 0) {
      this.contactsLoadingText.textContent = 'No contacts in contacts.csv yet. Add one above!';
      this.contactsLoadingText.classList.remove('hidden');
      this.contactsTableBox.classList.add('hidden');
      return;
    }

    this.contactsLoadingText.classList.add('hidden');
    this.contactsTableBox.classList.remove('hidden');

    this.contactsList.forEach(c => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>${c.name}</strong></td>
        <td><code>${c.email}</code></td>
      `;
      this.contactsTableBody.appendChild(tr);
    });
  }

  async addContact() {
    const name = this.contactNameInput.value.trim();
    const email = this.contactEmailInput.value.trim();
    if (!email) {
      this.showToast('Please enter an email address.', 'error');
      return;
    }

    try {
      const res = await fetch('/api/email/contacts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name || 'Customer', email: email })
      });
      const data = await res.json();
      if (data.success) {
        this.showToast(`✔ Added contact ${email}`, 'success');
        this.contactNameInput.value = '';
        this.contactEmailInput.value = '';
        this.loadContacts();
      } else {
        this.showToast(`Failed: ${data.error}`, 'error');
      }
    } catch (e) {
      this.showToast(`Error: ${e.message}`, 'error');
    }
  }

  /* ── Tab 3: Retry Simulator ── */
  async runRetrySimulation() {
    const failures = parseInt(this.retryFailuresInput.value) || 2;
    this.spinnerRetry.classList.remove('hidden');
    this.btnRunRetrySim.disabled = true;
    this.retryLogBox.classList.remove('hidden');
    this.retryLogBox.innerHTML = '<div style="color:var(--text-muted);">Starting exponential backoff simulation...</div>';

    try {
      const res = await fetch('/api/email/simulate-retry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ failures: failures })
      });
      const data = await res.json();

      if (data.success && data.steps) {
        this.retryLogBox.innerHTML = '';
        data.steps.forEach((step, idx) => {
          setTimeout(() => {
            const line = document.createElement('div');
            line.className = `retry-step-line ${step.status}`;
            if (step.status === 'failed') {
              line.innerHTML = `<span>[Attempt ${step.attempt}] ❌ ${step.error} &bull; ${step.action}</span>`;
            } else {
              line.innerHTML = `<span>[Attempt ${step.attempt}] ✔ ${step.action} (ID: ${step.messageId})</span>`;
            }
            this.retryLogBox.appendChild(line);
            this.retryLogBox.scrollTop = this.retryLogBox.scrollHeight;
          }, idx * 250);
        });
      }
    } catch (e) {
      this.retryLogBox.innerHTML = `<div class="red-text">Simulation failed: ${e.message}</div>`;
    } finally {
      this.spinnerRetry.classList.add('hidden');
      this.btnRunRetrySim.disabled = false;
    }
  }

  openInspect(logId) {
    const log = this.allLogs.find(l => l.id === logId);
    if (!log) return;

    this.modalInspectSubject.textContent = log.subject;
    this.modalInspectMeta.textContent = `To: ${log.recipient} • Provider: ${log.provider} • ID: ${log.message_id || 'N/A'}`;
    this.iframeInspect.srcdoc = log.html || `<div style="color:#fff; padding:20px; font-family:sans-serif;"><h3>${log.subject}</h3><p>Status: Delivered via ${log.provider}</p></div>`;
    this.modalInspect.classList.remove('hidden');
  }

  /* ── 6. Settings & Configuration (Image 5) ── */
  async loadSettings() {
    try {
      const res = await fetch('/api/email/config');
      const data = await res.json();
      if (data.success && data.config) {
        const cfg = data.config;
        if (this.settingsProviderSelect) {
          this.settingsProviderSelect.value = cfg.provider || 'mock';
          if (cfg.provider === 'smtp') {
            this.boxSmtpConfig.classList.remove('hidden');
          } else {
            this.boxSmtpConfig.classList.add('hidden');
          }
        }
        if (this.smtpHost) this.smtpHost.value = cfg.smtpHost || 'smtp.gmail.com';
        if (this.smtpPort) this.smtpPort.value = cfg.smtpPort || '587';
        if (this.smtpUser) this.smtpUser.value = cfg.smtpUser || '';
      }
    } catch (e) {
      console.warn('Failed to load settings:', e);
    }
  }

  async saveConfig() {
    this.spinnerSaveConfig.classList.remove('hidden');
    this.btnSaveConfig.disabled = true;
    if (this.alertBoxSettings) this.alertBoxSettings.classList.add('hidden');

    try {
      const provider = this.settingsProviderSelect ? this.settingsProviderSelect.value : 'mock';
      const payload = {
        provider: provider,
        smtpHost: this.smtpHost ? this.smtpHost.value : 'smtp.gmail.com',
        smtpPort: this.smtpPort ? this.smtpPort.value : '587',
        smtpUser: this.smtpUser ? this.smtpUser.value : '',
        smtpPass: this.smtpPass ? this.smtpPass.value : ''
      };

      const res = await fetch('/api/email/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();

      if (data.success) {
        this.setModalAlert(this.alertBoxSettings, this.alertTitleSettings, this.alertMsgSettings, 'success', 'SUCCESS', `Settings saved for [${provider.toUpperCase()}]!`);
        this.showToast(`✔ Settings saved for [${provider.toUpperCase()}]!`, 'success');
        this.checkHealth();
      } else {
        this.setModalAlert(this.alertBoxSettings, this.alertTitleSettings, this.alertMsgSettings, 'error', 'ERROR', data.error || 'Save failed.');
      }
    } catch (e) {
      this.setModalAlert(this.alertBoxSettings, this.alertTitleSettings, this.alertMsgSettings, 'error', 'ERROR', 'Server unreachable. Is the backend running?');
    } finally {
      this.spinnerSaveConfig.classList.add('hidden');
      this.btnSaveConfig.disabled = false;
    }
  }

  /* ── Canvas Dot-Grid Background ── */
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

  /* ── Utilities ── */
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
    }, 4000);
  }
}

// Global initialization
document.addEventListener('DOMContentLoaded', () => {
  window.modularEmailApp = new ModularEmailApp();
});
