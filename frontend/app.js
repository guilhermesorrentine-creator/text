const API_BASE = '/api/v1';

const app = {
    apiKey: localStorage.getItem('textstock_api_key') || '',
    tenantType: localStorage.getItem('textstock_tenant_type') || 'corporativo',
    currentPage: 1,
    currentLimit: 20,
    currentView: 'dashboard',
    revenueChart: null,
    expenseChart: null,
    lang: 'en',
    currency: 'USD',
    
    // Configurações do Connection Wizard
    selectedPlatform: null,
    wizardStep: 1,

    init() {
        this.bindEvents();
        
        const overlay = document.getElementById('auth-overlay');
        const userDisplay = document.getElementById('user-display');
        const btnLogout = document.getElementById('btn-logout');
        
        if (this.apiKey) {
            if (overlay) overlay.classList.add('hidden');
            if (userDisplay) userDisplay.classList.remove('hidden');
            if (btnLogout) btnLogout.classList.remove('hidden');
            
            const uName = localStorage.getItem('textstock_user_name') || 'Lojista';
            const uBus = localStorage.getItem('textstock_user_business') || 'Minha Loja';
            
            const uNameEl = document.getElementById('user-name');
            const uBusEl = document.getElementById('user-business');
            if (uNameEl) uNameEl.textContent = uName;
            if (uBusEl) uBusEl.textContent = uBus;
            
            this.adjustUIForTenantType();
            this.loadSettings();
        } else {
            if (overlay) overlay.classList.remove('hidden');
            this.adjustUIForTenantType();
            this.renderTranslations();
        }
    },

    toggleSidebar() {
        const sidebar = document.getElementById('app-sidebar');
        if (sidebar) {
            if (sidebar.classList.contains('-translate-x-full')) {
                sidebar.classList.remove('-translate-x-full');
            } else {
                sidebar.classList.add('-translate-x-full');
            }
        }
    },

    bindEvents() {
        document.getElementById('form-product').addEventListener('submit', (e) => {
            e.preventDefault();
            this.createProduct();
        });

        const settingsForm = document.getElementById('form-settings');
        if (settingsForm) {
            settingsForm.addEventListener('submit', (e) => this.saveSettings(e));
        }
    },

    test_ui_render() {
        console.log('Testing UI Render...');
        
        const mockData = {
            total_revenue: 125430.50,
            net_profit: 32400.75,
            holding_costs: 45000.00,
            critical_alerts: 3,
            recent_transactions: [
                { product: "PROD-001A", type: "IN", value: 50, provider: "asaas", date: new Date().toISOString() },
                { product: "PROD-002B", type: "OUT", value: 10, provider: "xero", date: new Date().toISOString() },
                { product: "PROD-003C", type: "OUT", value: 5, provider: "pluggy", date: new Date().toISOString() }
            ],
            revenue_trends: {
                labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                data: [1500, 2000, 1800, 2200, 2500, 1900, 2100]
            },
            expense_breakdown: {
                labels: ['Sale', 'Marketing', 'Rent', 'Operations'],
                data: [40, 30, 20, 10]
            }
        };

        // Render Dashboard Mock
        document.getElementById('metric-revenue').textContent = this.formatCurrency(mockData.total_revenue);
        
        const profitEl = document.getElementById('metric-profit');
        profitEl.textContent = this.formatCurrency(mockData.net_profit);
        profitEl.className = 'text-2xl font-bold text-green-400 tracking-tight';

        document.getElementById('metric-costs').textContent = this.formatCurrency(mockData.holding_costs);
        
        const alertsEl = document.getElementById('metric-alerts');
        const alertPulse = document.getElementById('alert-pulse');
        const cardAlerts = document.getElementById('card-alerts');
        
        alertsEl.textContent = mockData.critical_alerts;
        alertsEl.classList.add('text-red-400');
        alertPulse.classList.remove('hidden');
        cardAlerts.classList.add('border-red-500/50', 'shadow-[0_0_15px_rgba(239,68,68,0.2)]');

        // Render Desktop Table
        const tbody = document.getElementById('movimentacoes-table-body');
        tbody.innerHTML = mockData.recent_transactions.map(mov => {
            const isEntrada = mov.type === 'IN';
            const styleClass = isEntrada ? 'text-green-400 bg-green-500/10 border-green-500/20' : 'text-red-400 bg-red-500/10 border-red-500/20';
            const icon = isEntrada ? 'fa-arrow-turn-up' : 'fa-arrow-turn-down';
            const badgeHTML = this.getProviderBadge(mov.provider);
            
            return `
                <tr class="hover:bg-slate-800/40 transition-colors group">
                    <td class="px-6 py-4"><span class="text-gray-300 font-medium">ID-${mov.product.slice(-6).toUpperCase()}</span></td>
                    <td class="px-6 py-4"><span class="px-2.5 py-1.5 rounded-lg border ${styleClass} text-xs font-bold flex items-center w-max gap-2 tracking-wide"><i class="fa-solid ${icon}"></i> ${mov.type}</span></td>
                    <td class="px-6 py-4 text-right"><span class="text-white font-bold text-base">${mov.value} <span class="text-xs text-gray-500 font-normal">un.</span></span></td>
                    <td class="px-6 py-4">${badgeHTML}</td>
                    <td class="px-6 py-4 text-right text-gray-400 font-medium text-sm">${this.formatDate(mov.date)}</td>
                </tr>
            `;
        }).join('');

        // Render Mobile Cards
        const cardContainer = document.getElementById('movimentacoes-cards-container');
        cardContainer.innerHTML = mockData.recent_transactions.map(mov => {
            const isEntrada = mov.type === 'IN';
            const styleClass = isEntrada ? 'text-green-400 bg-green-500/10' : 'text-red-400 bg-red-500/10';
            const icon = isEntrada ? 'fa-arrow-turn-up' : 'fa-arrow-turn-down';
            const badgeHTML = this.getProviderBadge(mov.provider);

            return `
                <div class="mobile-card">
                    <div class="flex justify-between items-center">
                        <span class="text-gray-400 text-xs font-semibold">ID-${mov.product.slice(-6).toUpperCase()}</span>
                        <span class="text-[10px] text-gray-500">${this.formatDate(mov.date).split(',')[0]}</span>
                    </div>
                    <div class="flex justify-between items-center mt-1">
                        <span class="px-2 py-1 rounded text-[10px] font-bold ${styleClass} flex items-center gap-1">
                            <i class="fa-solid ${icon}"></i> ${mov.type}
                        </span>
                        <span class="text-white font-bold text-sm">${mov.value} un.</span>
                    </div>
                    <div class="flex justify-between items-center mt-1 pt-1.5 border-t border-slate-800/40">
                        <span class="text-[10px] text-gray-500">Source</span>
                        ${badgeHTML}
                    </div>
                </div>
            `;
        }).join('');

        this.updateCharts(mockData);
        this.showToast('Test mode rendered successfully!', 'success');
    },

    navigate(view) {
        document.querySelectorAll('.view-section').forEach(el => {
            el.classList.add('hidden');
            el.classList.remove('block');
        });
        
        const viewEl = document.getElementById(`view-${view}`);
        if (viewEl) {
            viewEl.classList.remove('hidden');
            viewEl.classList.add('block');
        }

        document.querySelectorAll('.nav-item').forEach(el => {
            el.classList.remove('sidebar-item-active', 'border-emerald-500/20', 'bg-emerald-500/10', 'shadow-[0_0_15px_rgba(59,130,246,0.15)]');
            el.classList.add('border-transparent');
            
            const h3 = el.querySelector('h3');
            if (h3) {
                h3.classList.remove('text-white');
                h3.classList.add('text-gray-400', 'group-hover:text-white');
            }
            const p = el.querySelector('p');
            if (p) {
                p.classList.remove('text-gray-400');
                p.classList.add('text-gray-500', 'group-hover:text-gray-400');
            }
            const i = el.querySelector('i');
            if (i) {
                i.classList.remove('text-emerald-400');
                i.classList.add('text-gray-400', 'group-hover:text-emerald-400');
            }
        });
        
        const activeNav = document.getElementById(`nav-${view}`);
        if(activeNav) {
            activeNav.classList.remove('border-transparent');
            activeNav.classList.add('sidebar-item-active');
            
            const h3 = activeNav.querySelector('h3');
            if (h3) {
                h3.classList.remove('text-gray-400', 'group-hover:text-white');
                h3.classList.add('text-white');
            }
            const p = activeNav.querySelector('p');
            if (p) {
                p.classList.remove('text-gray-500', 'group-hover:text-gray-400');
                p.classList.add('text-gray-400');
            }
            const i = activeNav.querySelector('i');
            if (i) {
                i.classList.remove('text-gray-400', 'group-hover:text-emerald-400');
                i.classList.add('text-emerald-400');
            }
        }

        this.currentView = view;
        
        if (view === 'dashboard') this.loadDashboard();
        if (view === 'inventory') {
            this.currentPage = 1;
            this.loadInventory();
        }
        if (view === 'finances') {
            this.loadFinances();
        }
        if (view === 'settings') {
            this.loadWizardConnections();
        }
        if (view === 'billing') {
            this.loadSettings();
        }

        // Fechar sidebar mobile ao navegar
        const sidebar = document.getElementById('app-sidebar');
        if (sidebar && !sidebar.classList.contains('-translate-x-full')) {
            sidebar.classList.add('-translate-x-full');
        }
    },

    async fetchApi(endpoint, options = {}) {
        if (!this.apiKey) {
            this.showToast('Access denied: API Key not configured.', 'error');
            return null;
        }

        const headers = {
            'Content-Type': 'application/json',
            'X-API-Key': this.apiKey,
            ...(options.headers || {})
        };

        try {
            const response = await fetch(`${API_BASE}${endpoint}`, { ...options, headers });
            
            // Try to parse as JSON first, but handle non-JSON responses gracefully
            const contentType = response.headers.get('content-type');
            let data;
            if (contentType && contentType.includes('application/json')) {
                data = await response.json();
            } else {
                const text = await response.text();
                data = { error: text || `HTTP ${response.status}: ${response.statusText}` };
            }
            
            if (!response.ok) {
                // If 401 Unauthorized, automatically log out to prevent infinite error state
                if (response.status === 401) {
                    console.warn('Unauthorized API call. Logging out...');
                    this.logout();
                }
                throw data;
            }
            return data;
        } catch (error) {
            console.error('API Error:', error);
            const msg = error.error || error.message || 'Server connection error.';
            this.showToast(msg, 'error');
            return null;
        }
    },

    translate(key) {
        if (window.i18n && window.i18n[this.lang] && window.i18n[this.lang][key]) {
            return window.i18n[this.lang][key];
        }
        return (window.i18n && window.i18n['en'] && window.i18n['en'][key]) ? window.i18n['en'][key] : key;
    },

    renderTranslations() {
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.getAttribute('data-i18n');
            el.textContent = this.translate(key);
        });
    },

    async loadSettings() {
        if (!this.apiKey) return;
        const data = await this.fetchApi('/tenant/settings');
        if (data) {
            this.lang = data.language || 'en';
            this.currency = data.currency_code || 'USD';
            
            const langEl = document.getElementById('settings-lang');
            if (langEl) langEl.value = this.lang;
            const currEl = document.getElementById('settings-currency');
            if (currEl) currEl.value = this.currency;
            
            const phoneEl = document.getElementById('settings-whatsapp-phone');
            if (phoneEl) phoneEl.value = data.whatsapp_phone || '';

            // Atualiza o Status de Faturamento do Painel
            const statusAssinatura = data.status_assinatura || 'pending';
            const badgeEl = document.getElementById('billing-status-badge');
            const textEl = document.getElementById('billing-status-text');
            if (badgeEl && textEl) {
                if (statusAssinatura === 'ativo') {
                    badgeEl.textContent = 'Ativo';
                    badgeEl.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
                    textEl.textContent = 'Ativa e Regular';
                    textEl.className = 'text-emerald-400 font-bold';
                } else {
                    badgeEl.textContent = 'Pendente';
                    badgeEl.className = 'px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-500/10 text-amber-400 border border-amber-500/20';
                    textEl.textContent = 'Pendente / Expirada';
                    textEl.className = 'text-amber-400 font-bold animate-pulse';
                }
            }
        }
        this.renderTranslations();
        this.loadDashboard();
    },
    
    async saveSettings(e) {
        e.preventDefault();
        const lang = document.getElementById('settings-lang').value;
        const currency = document.getElementById('settings-currency').value;
        const phone = document.getElementById('settings-whatsapp-phone').value.trim();
        
        const res = await this.fetchApi('/tenant/settings', {
            method: 'PATCH',
            body: JSON.stringify({ language: lang, currency_code: currency, whatsapp_phone: phone })
        });
        
        if (res) {
            this.lang = lang;
            this.currency = currency;
            this.renderTranslations();
            this.loadDashboard();
            this.showToast('Settings saved successfully!', 'success');
        }
    },

    async checkoutMercadoPago() {
        this.showToast('Iniciando Checkout Mercado Pago...', 'success');
        const res = await this.fetchApi('/mercadopago/checkout', {
            method: 'POST',
            body: JSON.stringify({ plan_name: 'TextStock Pro', amount: 99.00 })
        });
        if (res && res.url) {
            this.showToast('Redirecionando para o Mercado Pago...', 'success');
            setTimeout(() => {
                window.location.href = res.url;
            }, 1000);
        } else {
            this.showToast('Falha ao iniciar checkout do Mercado Pago.', 'error');
        }
    },

    async checkoutStripe() {
        this.showToast('Iniciando Checkout Stripe...', 'success');
        const res = await this.fetchApi('/stripe/checkout', {
            method: 'POST',
            body: JSON.stringify({ price_id: 'price_1Taec1IfIOf4CniDFxIdiKeg' }) // ID de preço fictício/configurado para a Stripe
        });
        if (res && res.url) {
            this.showToast('Redirecionando para a Stripe...', 'success');
            setTimeout(() => {
                window.location.href = res.url;
            }, 1000);
        } else {
            this.showToast('Falha ao iniciar checkout da Stripe.', 'error');
        }
    },

    async openStripePortal() {
        this.showToast('Redirecionando para o Portal de Faturamento...', 'success');
        try {
            const res = await this.fetchApi('/stripe/portal', {
                method: 'POST'
            });
            if (res && res.url) {
                setTimeout(() => {
                    window.location.href = res.url;
                }, 1000);
            } else {
                this.showToast(res && res.error ? res.error : 'Falha ao abrir portal de faturamento.', 'error');
            }
        } catch(e) {
            console.error('Error opening Stripe Portal', e);
            this.showToast('Erro de rede ao conectar com Stripe.', 'error');
        }
    },

    // --- LOGICA DO WIZARD DE CONEXÕES PREMIUM ---
    setWizardStep(step) {
        this.wizardStep = step;
        
        // Atualiza abas do wizard
        for (let i = 1; i <= 3; i++) {
            const tab = document.getElementById(`wizard-tab-${i}`);
            const content = document.getElementById(`wizard-step-${i}`);
            
            if (i === step) {
                tab.classList.add('active', 'text-white');
                tab.classList.remove('text-gray-500');
                tab.disabled = false;
                content.classList.remove('hidden');
                content.classList.add('block');
            } else {
                tab.classList.remove('active', 'text-white');
                tab.classList.add('text-gray-500');
                content.classList.remove('block');
                content.classList.add('hidden');
            }
        }
    },

    selectWizardPlatform(platform) {
        this.selectedPlatform = platform;
        const titleEl = document.getElementById('wizard-platform-title');
        titleEl.textContent = platform === 'ASAAS' ? 'Asaas Pay' : (platform === 'XERO' ? 'Xero' : (platform === 'PLUGGY' ? 'Pluggy' : 'Plaid'));
        
        const container = document.getElementById('form-credentials-container');
        
        // Renders visual key form based on platform
        if (platform === 'ASAAS') {
            container.innerHTML = `
                <div class="space-y-4">
                    <div>
                        <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_asaas_token')}</label>
                        <input type="password" id="wizard-input-key" required placeholder="asaas_api_..." class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-indigo-500 transition-all placeholder-slate-600">
                    </div>
                </div>
            `;
        } else if (platform === 'XERO') {
            container.innerHTML = `
                <div class="space-y-4">
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_client_id')}</label>
                            <input type="text" id="wizard-input-client" required placeholder="Client ID" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-cyan-500 transition-all placeholder-slate-600">
                        </div>
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_client_secret')}</label>
                            <input type="password" id="wizard-input-secret" required placeholder="Secret Key" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-cyan-500 transition-all placeholder-slate-600">
                        </div>
                    </div>
                    <div>
                        <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_xero_tenant_id')}</label>
                        <input type="text" id="wizard-input-tenant" required placeholder="xero-tenant-id-uuid" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-cyan-500 transition-all placeholder-slate-600">
                    </div>
                </div>
            `;
        } else if (platform === 'PLUGGY') {
            container.innerHTML = `
                <div class="space-y-4">
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_pluggy_client_id')}</label>
                            <input type="text" id="wizard-input-client" required placeholder="Pluggy Client ID" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600">
                        </div>
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_pluggy_client_secret')}</label>
                            <input type="password" id="wizard-input-secret" required placeholder="Pluggy Client Secret" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 transition-all placeholder-slate-600">
                        </div>
                    </div>
                    <div class="pt-2 text-center">
                        <button onclick="app.launchBankWidget('pluggy')" class="w-full bg-slate-800 hover:bg-slate-700 text-emerald-400 border border-emerald-500/20 py-3 rounded-xl text-xs font-bold transition-all flex justify-center items-center gap-1.5">
                            <i class="fa-solid fa-building-columns"></i> ${this.translate('btn_connect_pluggy')}
                        </button>
                    </div>
                </div>
            `;
        } else if (platform === 'PLAID') {
            container.innerHTML = `
                <div class="space-y-4">
                    <div class="grid grid-cols-2 gap-4">
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_plaid_client_id')}</label>
                            <input type="text" id="wizard-input-client" required placeholder="Plaid Client ID" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600">
                        </div>
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-1.5">${this.translate('lbl_plaid_client_secret')}</label>
                            <input type="password" id="wizard-input-secret" required placeholder="Plaid Secret" class="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-blue-500 transition-all placeholder-slate-600">
                        </div>
                    </div>
                    <div class="pt-2 text-center">
                        <button onclick="app.launchBankWidget('plaid')" class="w-full bg-slate-800 hover:bg-slate-700 text-blue-400 border border-blue-500/20 py-3 rounded-xl text-xs font-bold transition-all flex justify-center items-center gap-1.5">
                            <i class="fa-solid fa-globe"></i> ${this.translate('btn_connect_plaid')}
                        </button>
                    </div>
                </div>
            `;
        }

        // Habilita a aba 2 e navega
        const tab2 = document.getElementById('wizard-tab-2');
        tab2.disabled = false;
        this.setWizardStep(2);
    },

    async saveWizardPlatformCredentials() {
        if (!this.apiKey || !this.selectedPlatform) return;
        
        let credentials = {};
        if (this.selectedPlatform === 'ASAAS') {
            credentials = document.getElementById('wizard-input-key').value.trim();
        } else if (this.selectedPlatform === 'XERO') {
            credentials = {
                client_id: document.getElementById('wizard-input-client').value.trim(),
                client_secret: document.getElementById('wizard-input-secret').value.trim(),
                xero_tenant_id: document.getElementById('wizard-input-tenant').value.trim()
            };
        } else {
            // Bancos via widget
            credentials = {
                client_id: document.getElementById('wizard-input-client').value.trim(),
                client_secret: document.getElementById('wizard-input-secret').value.trim()
            };
        }

        const res = await this.fetchApi('/integracoes/config', {
            method: 'POST',
            body: JSON.stringify({
                platform: this.selectedPlatform,
                credentials
            })
        });

        if (res) {
            this.showToast(`Plataforma ${this.selectedPlatform} configurada!`, 'success');
            this.loadWizardConnections();
            
            // Habilita a aba 3 e navega
            const tab3 = document.getElementById('wizard-tab-3');
            tab3.disabled = false;
            this.setWizardStep(3);
        }
    },

    async loadWizardConnections() {
        if (!this.apiKey) return;
        const container = document.getElementById('wizard-active-connections-list');
        container.innerHTML = `<div class="text-center py-6 text-gray-500"><i class="fa-solid fa-spinner fa-spin text-lg mb-2"></i><br>Listing active feeds...</div>`;

        try {
            const erps = await this.fetchApi('/integracoes') || [];
            const bancos = await this.fetchApi('/integracoes/bancos') || [];


            if (erps.length === 0 && bancos.length === 0) {
                container.innerHTML = `
                    <div class="text-center py-8 bg-slate-950/40 rounded-xl border border-slate-800 p-6 flex flex-col items-center justify-center">
                        <i class="fa-solid fa-link-slash text-2xl text-gray-600 mb-4"></i>
                        <h4 class="text-xs font-bold text-white mb-1">Nenhuma conexão ativa</h4>
                        <p class="text-[10px] text-gray-500 leading-normal max-w-sm">Vá até a aba "1. Select Platform" para conectar o Asaas, Xero, Plaid ou Pluggy e começar.</p>
                    </div>
                `;
                return;
            }

            let html = '';
            
            // Renderiza ERPs (Asaas / Xero)
            erps.forEach(erp => {
                const border = erp.platform === 'ASAAS' ? 'border-indigo-500/20 bg-indigo-500/5' : 'border-cyan-500/20 bg-cyan-500/5';
                const tagColor = erp.platform === 'ASAAS' ? 'bg-indigo-500/10 text-indigo-400' : 'bg-cyan-500/10 text-cyan-400';
                
                html += `
                    <div class="p-4 rounded-xl border ${border} flex justify-between items-center shadow-lg">
                        <div class="flex items-center gap-3">
                            <div class="w-10 h-10 rounded-lg bg-slate-950 flex items-center justify-center text-lg ${erp.platform === 'ASAAS' ? 'text-indigo-400' : 'text-cyan-400'}">
                                <i class="fa-solid ${erp.platform === 'ASAAS' ? 'fa-credit-card' : 'fa-cloud'}"></i>
                            </div>
                            <div>
                                <h4 class="text-xs font-bold text-white flex items-center gap-2">
                                    ${erp.platform}
                                    <span class="text-[8px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${tagColor}">${this.translate('status_active')}</span>
                                </h4>
                                <p class="text-[9px] text-gray-500 mt-0.5">${this.translate('sync_desc')}</p>
                            </div>
                        </div>
                        <div class="flex items-center gap-2">
                            <span class="relative flex h-2 w-2 glowing-pulse-green">
                                <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                                <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                            </span>
                        </div>
                    </div>
                `;
            });

            // Renderiza Bancos Conectados (Pluggy / Plaid)
            bancos.forEach(bc => {
                const border = bc.provider === 'pluggy' ? 'border-emerald-500/20 bg-emerald-500/5' : 'border-blue-500/20 bg-blue-500/5';
                const tagColor = bc.provider === 'pluggy' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-blue-500/10 text-blue-400';
                
                html += `
                    <div class="p-4 rounded-xl border ${border} flex justify-between items-center shadow-lg">
                        <div class="flex items-center gap-3">
                            <div class="w-10 h-10 rounded-lg bg-slate-950 flex items-center justify-center text-lg ${bc.provider === 'pluggy' ? 'text-emerald-400' : 'text-blue-400'}">
                                <i class="fa-solid fa-building-columns"></i>
                            </div>
                            <div>
                                <h4 class="text-xs font-bold text-white flex items-center gap-2">
                                    ${bc.provider.toUpperCase()}
                                    <span class="text-[8px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${tagColor}">${this.translate('status_active')}</span>
                                </h4>
                                <p class="text-[9px] text-gray-500 mt-0.5">${this.translate('connection_id_label')}<span class="font-mono text-[8px]">${bc.connection_id.slice(0, 16)}...</span></p>
                            </div>
                        </div>
                        <div class="flex items-center gap-2">
                            <span class="relative flex h-2 w-2 glowing-pulse-green">
                                <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                                <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                            </span>
                        </div>
                    </div>
                `;
            });

            container.innerHTML = html;
            
            // Habilita as abas de forma robusta
            document.getElementById('wizard-tab-3').disabled = false;
        } catch(e) {
            logger.error(e);
            container.innerHTML = `<div class="text-center py-6 text-red-400"><i class="fa-solid fa-circle-exclamation text-lg mb-2"></i><br>Erro ao carregar feeds activos.</div>`;
        }
    },

    async launchBankWidget(provider) {
        this.showToast(`Inicializando widget ${provider}...`, 'success');
        if (provider === 'plaid') {
            await this.connectBank();
        } else {
            // Simulação de Pluggy Widget
            setTimeout(() => {
                const connectionId = "conn_pluggy_mock_" + Math.random().toString(36).substring(7);
                this.exchangeWidgetToken('pluggy', connectionId);
            }, 1000);
        }
    },

    async exchangeWidgetToken(provider, token) {
        const res = await this.fetchApi('/integracoes/bancos/conectar', {
            method: 'POST',
            body: JSON.stringify({
                provider,
                public_token: token
            })
        });

        if (res) {
            this.showToast(`${provider.toUpperCase()} conectado com sucesso!`, 'success');
            this.loadWizardConnections();
            this.setWizardStep(3);
        }
    },

    getProviderBadge(provider) {
        if (!provider) return '<span class="badge-provider bg-slate-800 text-gray-400">Local</span>';
        
        const prov = provider.toLowerCase();
        let icon = 'fa-building-columns';
        if (prov === 'stripe') icon = 'fa-stripe';
        if (prov === 'xero') icon = 'fa-cloud';
        if (prov === 'asaas') icon = 'fa-credit-card';

        return `<span class="badge-provider badge-${prov}"><i class="fa-brands ${icon} fa-xs"></i> ${provider}</span>`;
    },

    formatCurrency(value) {
        return new Intl.NumberFormat(this.lang, { style: 'currency', currency: this.currency }).format(value);
    },

    formatDate(isoString) {
        const d = new Date(isoString);
        return d.toLocaleString(this.lang === 'pt' ? 'pt-BR' : 'en-US', { 
            month: 'short', day: 'numeric', year: 'numeric', 
            hour: '2-digit', minute: '2-digit' 
        });
    },

    async loadDashboard() {
        const tbody = document.getElementById('movimentacoes-table-body');
        const cardContainer = document.getElementById('movimentacoes-cards-container');
        
        tbody.innerHTML = `<tr><td colspan="5" class="px-6 py-12 text-center text-gray-500">
            <i class="fa-solid fa-circle-notch fa-spin text-xl text-emerald-500 mb-2"></i><br>${this.translate('status_loading')}
        </td></tr>`;
        cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500"><i class="fa-solid fa-spinner fa-spin text-lg mb-2"></i><br>${this.translate('status_loading')}</div>`;
        
        const data = await this.fetchApi('/dashboard/metrics');
        if (!data) {
            tbody.innerHTML = `<tr><td colspan="5" class="px-6 py-12 text-center text-red-500">
                <i class="fa-solid fa-triangle-exclamation text-2xl mb-2"></i><br>Failed to communicate with API
            </td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-red-500">Failed to connect to API</div>`;
            return;
        }

        document.getElementById('metric-revenue').textContent = this.formatCurrency(data.total_revenue || 0);
        
        const profitEl = document.getElementById('metric-profit');
        const profitValue = data.net_profit || 0;
        profitEl.textContent = this.formatCurrency(profitValue);
        if (profitValue >= 0) {
            profitEl.className = 'text-2xl font-bold text-green-400 tracking-tight';
        } else {
            profitEl.className = 'text-2xl font-bold text-red-400 tracking-tight';
        }

        document.getElementById('metric-costs').textContent = this.formatCurrency(data.holding_costs || 0);
        
        const alertsEl = document.getElementById('metric-alerts');
        const alertPulse = document.getElementById('alert-pulse');
        const cardAlerts = document.getElementById('card-alerts');
        
        alertsEl.textContent = data.critical_alerts || 0;
        if ((data.critical_alerts || 0) > 0) {
            alertsEl.classList.add('text-red-400');
            alertPulse.classList.remove('hidden');
            cardAlerts.classList.add('border-red-500/50', 'shadow-[0_0_15px_rgba(239,68,68,0.2)]');
        } else {
            alertsEl.classList.remove('text-red-400');
            alertPulse.classList.add('hidden');
            cardAlerts.classList.remove('border-red-500/50', 'shadow-[0_0_15px_rgba(239,68,68,0.2)]');
        }

        if (data.recent_transactions && data.recent_transactions.length > 0) {
            // Render Desktop Table Rows
            tbody.innerHTML = data.recent_transactions.map(mov => {
                const isEntrada = mov.type === 'IN';
                const styleClass = isEntrada 
                    ? 'text-green-400 bg-green-500/10 border-green-500/20' 
                    : 'text-red-400 bg-red-500/10 border-red-500/20';
                const icon = isEntrada ? 'fa-arrow-turn-up' : 'fa-arrow-turn-down';
                const badgeHTML = this.getProviderBadge(mov.provider || 'local');
                
                return `
                    <tr class="hover:bg-slate-800/40 transition-colors group">
                        <td class="px-6 py-4">
                            <span class="text-gray-300 font-medium">ID-${mov.product.slice(-6).toUpperCase()}</span>
                        </td>
                        <td class="px-6 py-4">
                            <span class="px-2.5 py-1.5 rounded-lg border ${styleClass} text-xs font-bold flex items-center w-max gap-2 tracking-wide">
                                <i class="fa-solid ${icon}"></i> ${mov.type}
                            </span>
                        </td>
                        <td class="px-6 py-4 text-right">
                            <span class="text-white font-bold text-base">${mov.value} <span class="text-xs text-gray-500 font-normal">un.</span></span>
                        </td>
                        <td class="px-6 py-4">
                            ${badgeHTML}
                        </td>
                        <td class="px-6 py-4 text-right text-gray-400 font-medium text-sm">
                            ${this.formatDate(mov.date)}
                        </td>
                    </tr>
                `;
            }).join('');

            // Render Mobile Cards
            cardContainer.innerHTML = data.recent_transactions.map(mov => {
                const isEntrada = mov.type === 'IN';
                const styleClass = isEntrada ? 'text-green-400 bg-green-500/10' : 'text-red-400 bg-red-500/10';
                const icon = isEntrada ? 'fa-arrow-turn-up' : 'fa-arrow-turn-down';
                const badgeHTML = this.getProviderBadge(mov.provider || 'local');

                return `
                    <div class="mobile-card text-left">
                        <div class="flex justify-between items-center">
                            <span class="text-gray-400 text-xs font-semibold">ID-${mov.product.slice(-6).toUpperCase()}</span>
                            <span class="text-[10px] text-gray-500">${this.formatDate(mov.date).split(',')[0]}</span>
                        </div>
                        <div class="flex justify-between items-center mt-1">
                            <span class="px-2 py-1 rounded text-[10px] font-bold ${styleClass} flex items-center gap-1">
                                <i class="fa-solid ${icon}"></i> ${mov.type}
                            </span>
                            <span class="text-white font-bold text-sm">${mov.value} un.</span>
                        </div>
                        <div class="flex justify-between items-center mt-1 pt-1.5 border-t border-slate-800/40">
                            <span class="text-[10px] text-gray-500">Source</span>
                            ${badgeHTML}
                        </div>
                    </div>
                `;
            }).join('');
        } else {
            tbody.innerHTML = `<tr><td colspan="5" class="px-6 py-12 text-center text-gray-500"><i class="fa-solid fa-box-open text-2xl mb-2"></i><br>No recent transactions.</td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500">No transactions recorded yet.</div>`;
        }

        this.updateCharts(data);
    },

    updateCharts(data) {
        Chart.defaults.color = '#94a3b8';
        Chart.defaults.font.family = 'Inter, sans-serif';

        // Revenue Trends Chart
        const ctxRev = document.getElementById('revenueChart').getContext('2d');
        if (this.revenueChart) {
            this.revenueChart.data.labels = data.revenue_trends.labels;
            this.revenueChart.data.datasets[0].data = data.revenue_trends.data;
            this.revenueChart.update();
        } else {
            const gradient = ctxRev.createLinearGradient(0, 0, 0, 400);
            gradient.addColorStop(0, 'rgba(16, 185, 129, 0.5)');
            gradient.addColorStop(1, 'rgba(16, 185, 129, 0.0)');

            this.revenueChart = new Chart(ctxRev, {
                type: 'line',
                data: {
                    labels: data.revenue_trends.labels,
                    datasets: [{
                        label: this.translate('kpi_revenue'),
                        data: data.revenue_trends.data,
                        borderColor: '#10b981',
                        backgroundColor: gradient,
                        borderWidth: 2,
                        tension: 0.4,
                        fill: true,
                        pointBackgroundColor: '#10b981',
                        pointBorderColor: '#fff',
                        pointHoverBackgroundColor: '#fff',
                        pointHoverBorderColor: '#10b981',
                        pointRadius: 4,
                        pointHoverRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true, grid: { color: 'rgba(51, 65, 85, 0.5)' } },
                        x: { grid: { display: false } }
                    }
                }
            });
        }

        // Expense Breakdown Chart
        const ctxExp = document.getElementById('expenseChart').getContext('2d');
        if (this.expenseChart) {
            this.expenseChart.data.labels = data.expense_breakdown.labels;
            this.expenseChart.data.datasets[0].data = data.expense_breakdown.data;
            this.expenseChart.update();
        } else {
            this.expenseChart = new Chart(ctxExp, {
                type: 'doughnut',
                data: {
                    labels: data.expense_breakdown.labels,
                    datasets: [{
                        data: data.expense_breakdown.data,
                        backgroundColor: ['#10b981', '#635bff', '#f59e0b', '#8b5cf6'],
                        borderWidth: 0,
                        hoverOffset: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { padding: 20, usePointStyle: true, color: '#94a3b8' } },
                        tooltip: {
                            callbacks: {
                                label: (context) => {
                                    const value = context.raw || 0;
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0;
                                    return ` ${context.label}: ${this.formatCurrency(value)} (${percentage}%)`;
                                }
                            }
                        }
                    },
                    cutout: '75%'
                }
            });
        }
    },

    async loadInventory() {
        const tbody = document.getElementById('inventory-table-body');
        const cardContainer = document.getElementById('inventory-cards-container');

        if (!this.apiKey) {
            const emptyHTML = `<tr><td colspan="6" class="px-6 py-12 text-center text-gray-500">
                <i class="fa-solid fa-key text-2xl mb-2"></i><br>Awaiting API key to load products.
            </td></tr>`;
            tbody.innerHTML = emptyHTML;
            cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500">Awaiting API Key...</div>`;
            return;
        }

        tbody.innerHTML = `<tr><td colspan="6" class="px-6 py-12 text-center text-gray-500">
            <i class="fa-solid fa-spinner fa-spin text-2xl mb-2"></i><br>${this.translate('status_loading')}
        </td></tr>`;
        cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500"><i class="fa-solid fa-spinner fa-spin text-lg mb-2"></i><br>${this.translate('status_loading')}</div>`;
        
        const data = await this.fetchApi(`/estoque?page=${this.currentPage}&limit=${this.currentLimit}`);
        if (!data) return;

        document.getElementById('current-page').textContent = this.currentPage;
        
        const totalItems = data.total;
        const showingCurrent = data.data.length;
        document.getElementById('pagination-info').textContent = `Page ${this.currentPage} • Showing ${showingCurrent} of ${totalItems} product(s)`;
        
        const btnPrev = document.getElementById('btn-prev');
        const btnNext = document.getElementById('btn-next');
        
        btnPrev.disabled = this.currentPage === 1;
        btnNext.disabled = (this.currentPage * this.currentLimit) >= totalItems;

        if (data.data.length > 0) {
            // Render Desktop Table
            tbody.innerHTML = data.data.map(p => {
                const isCritico = p.quantidade < 5;
                const qtdPill = isCritico 
                    ? '<span class="px-2 py-0.5 rounded bg-red-500/20 text-red-400 font-bold border border-red-500/30 flex items-center justify-center gap-1 w-max mx-auto"><i class="fa-solid fa-circle-exclamation text-[10px]"></i> ' + p.quantidade + '</span>'
                    : '<span class="text-gray-300 font-medium">' + p.quantidade + '</span>';
                
                const lucro = p.preco_venda - p.preco_custo;
                const margemBruta = p.preco_venda > 0 ? ((lucro / p.preco_venda) * 100).toFixed(1) : '0.0';

                return `
                    <tr class="hover:bg-slate-800/40 transition-colors">
                        <td class="px-6 py-4">
                            <span class="font-semibold text-white tracking-wide">${p.nome}</span>
                        </td>
                        <td class="px-6 py-4">
                            <span class="text-xs tracking-wider font-mono text-gray-400 bg-slate-900 border border-slate-800 px-2 py-1 rounded shadow-inner">
                                ${p.sku}
                            </span>
                        </td>
                        <td class="px-6 py-4 text-center">
                            ${qtdPill}
                        </td>
                        <td class="px-6 py-4 text-gray-300">${this.formatCurrency(p.preco_custo)}</td>
                        <td class="px-6 py-4 font-semibold text-white bg-dark-900/20">${this.formatCurrency(p.preco_venda)}</td>
                        <td class="px-6 py-4 text-right">
                            <div class="flex flex-col items-end">
                                <span class="font-bold text-green-400">+${this.formatCurrency(lucro)}</span>
                                <span class="text-[10px] text-gray-500 font-bold tracking-wider">${margemBruta}% MG</span>
                            </div>
                        </td>
                    </tr>
                `;
            }).join('');

            // Render Mobile Cards
            cardContainer.innerHTML = data.data.map(p => {
                const isCritico = p.quantidade < 5;
                const styleClass = isCritico ? 'border-red-500/30 bg-red-500/5' : '';
                const stockBadge = isCritico
                    ? '<span class="px-2 py-0.5 rounded text-[10px] bg-red-500/20 text-red-400 border border-red-500/30 font-bold"><i class="fa-solid fa-circle-exclamation text-[8px] mr-1"></i>LOW STOCK</span>'
                    : `<span class="px-2 py-0.5 rounded text-[10px] bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold">${p.quantidade} un.</span>`;
                
                const lucro = p.preco_venda - p.preco_custo;
                const margemBruta = p.preco_venda > 0 ? ((lucro / p.preco_venda) * 100).toFixed(1) : '0.0';

                return `
                    <div class="mobile-card text-left ${styleClass}">
                        <div class="flex justify-between items-start">
                            <div>
                                <h4 class="font-bold text-white text-sm">${p.nome}</h4>
                                <span class="text-[9px] font-mono text-gray-500 uppercase">${p.sku}</span>
                            </div>
                            ${stockBadge}
                        </div>
                        <div class="grid grid-cols-2 gap-4 mt-2 pt-2 border-t border-slate-800/40 text-[10px] text-gray-500">
                            <div>
                                <p>Cost: <span class="text-white font-medium">${this.formatCurrency(p.preco_custo)}</span></p>
                                <p>Sale: <span class="text-emerald-400 font-bold">${this.formatCurrency(p.preco_venda)}</span></p>
                            </div>
                            <div class="text-right">
                                <p>Profit: <span class="text-green-400 font-bold">+${this.formatCurrency(lucro)}</span></p>
                                <p class="text-[9px] font-bold text-slate-400">${margemBruta}% MG</p>
                            </div>
                        </div>
                    </div>
                `;
            }).join('');
        } else {
            tbody.innerHTML = `<tr><td colspan="6" class="px-6 py-12 text-center text-gray-500"><i class="fa-solid fa-folder-open text-2xl mb-2"></i><br>Your stock is empty. Click 'New Product'.</td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500">Inventory is currently empty.</div>`;
        }
    },

    changePage(delta) {
        this.currentPage += delta;
        if (this.currentPage < 1) this.currentPage = 1;
        this.loadInventory();
    },

    openModal() {
        const backdrop = document.getElementById('modal-backdrop');
        const modal = document.getElementById('product-modal');
        
        backdrop.classList.remove('hidden');
        modal.classList.remove('hidden');
        
        setTimeout(() => {
            backdrop.classList.remove('opacity-0');
            modal.classList.remove('opacity-0', 'scale-95');
            modal.classList.add('opacity-100', 'scale-100');
        }, 10);
        
        document.getElementById('form-product').reset();
        document.getElementById('p-nome').focus();
    },

    closeModal() {
        const backdrop = document.getElementById('modal-backdrop');
        const modal = document.getElementById('product-modal');
        
        backdrop.classList.add('opacity-0');
        modal.classList.remove('opacity-100', 'scale-100');
        modal.classList.add('opacity-0', 'scale-95');
        
        setTimeout(() => {
            backdrop.classList.add('hidden');
            modal.classList.add('hidden');
        }, 300);
    },

    async createProduct() {
        const payload = {
            nome: document.getElementById('p-nome').value.trim(),
            sku: document.getElementById('p-sku').value.trim().toUpperCase(),
            quantidade: parseInt(document.getElementById('p-qtd').value, 10),
            preco_custo: parseFloat(document.getElementById('p-custo').value),
            preco_venda: parseFloat(document.getElementById('p-venda').value)
        };

        const result = await this.fetchApi('/produtos', {
            method: 'POST',
            body: JSON.stringify(payload)
        });

        if (result) {
            this.showToast(`Product '${payload.nome}' created successfully!`, 'success');
            this.closeModal();
            this.loadInventory(); 
        }
    },

    async loadFinances() {
        const tbody = document.getElementById('finances-table-body');
        const cardContainer = document.getElementById('finances-cards-container');

        if (!this.apiKey) {
            tbody.innerHTML = `<tr><td colspan="8" class="px-6 py-12 text-center text-gray-500"><i class="fa-solid fa-key text-2xl mb-2"></i><br>Awaiting API key to load finances.</td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500">Awaiting API key...</div>`;
            return;
        }

        tbody.innerHTML = `<tr><td colspan="8" class="px-6 py-12 text-center text-gray-500"><i class="fa-solid fa-spinner fa-spin text-2xl mb-2"></i><br>${this.translate('status_loading')}</td></tr>`;
        cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500"><i class="fa-solid fa-spinner fa-spin text-lg mb-2"></i><br>${this.translate('status_loading')}</div>`;

        const txs = await this.fetchApi('/integracoes/bancos/transacoes');
        if (!txs) {
            tbody.innerHTML = `<tr><td colspan="8" class="px-6 py-12 text-center text-red-500"><i class="fa-solid fa-circle-exclamation text-2xl mb-2"></i><br>Failed to load finance data.</td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-red-500">Failed to load finance data.</div>`;
            return;
        }

        if (txs.length === 0) {
            tbody.innerHTML = `<tr><td colspan="8" class="px-6 py-12 text-center text-gray-500"><i class="fa-solid fa-receipt text-2xl mb-2"></i><br>Nenhuma transação financeira sincronizada. Conecte contas bancárias nas Configurações.</td></tr>`;
            cardContainer.innerHTML = `<div class="text-center py-6 text-gray-500">Nenhuma transação encontrada.</div>`;
            return;
        }

        // Render Desktop Table Rows
        tbody.innerHTML = txs.map(txn => {
            const isReceipt = txn.type === 'RECEIPT';
            const typePill = isReceipt
                ? '<span class="px-2.5 py-1 rounded-lg border border-green-500/20 text-green-400 bg-green-500/10 text-xs font-bold flex items-center w-max gap-1"><i class="fa-solid fa-arrow-trend-up"></i> RECEIPT</span>'
                : '<span class="px-2.5 py-1 rounded-lg border border-red-500/20 text-red-400 bg-red-500/10 text-xs font-bold flex items-center w-max gap-1"><i class="fa-solid fa-arrow-trend-down"></i> EXPENSE</span>';

            const statusClass = txn.status === 'CONFIRMED'
                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                : 'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20';

            const badgeHTML = this.getProviderBadge(txn.provider);

            return `
                <tr class="hover:bg-slate-800/40 transition-colors">
                    <td class="px-6 py-4 font-medium text-white">${txn.name}</td>
                    <td class="px-6 py-4">${badgeHTML}</td>
                    <td class="px-6 py-4 font-bold text-gray-200">${this.formatCurrency(txn.amount)}</td>
                    <td class="px-6 py-4 font-bold text-emerald-400">${this.formatCurrency(txn.net)}</td>
                    <td class="px-6 py-4 text-gray-400">${this.formatCurrency(txn.fee)}</td>
                    <td class="px-6 py-4">${typePill}</td>
                    <td class="px-6 py-4"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${statusClass}">${txn.status}</span></td>
                    <td class="px-6 py-4 text-right text-gray-400 text-sm font-medium">${this.formatDate(txn.date)}</td>
                </tr>
            `;
        }).join('');

        // Render Mobile Cards
        cardContainer.innerHTML = txs.map(txn => {
            const isReceipt = txn.type === 'RECEIPT';
            const typePill = isReceipt
                ? '<span class="px-2 py-0.5 rounded bg-green-500/10 text-green-400 font-bold border border-green-500/20 text-[10px] flex items-center gap-1"><i class="fa-solid fa-arrow-trend-up"></i> RECEIPT</span>'
                : '<span class="px-2 py-0.5 rounded bg-red-500/10 text-red-400 font-bold border border-red-500/20 text-[10px] flex items-center gap-1"><i class="fa-solid fa-arrow-trend-down"></i> EXPENSE</span>';

            const statusClass = txn.status === 'CONFIRMED'
                ? 'bg-emerald-500/10 text-emerald-400'
                : 'bg-yellow-500/10 text-yellow-400';

            const badgeHTML = this.getProviderBadge(txn.provider);

            return `
                <div class="mobile-card text-left">
                    <div class="flex justify-between items-start">
                        <div>
                            <h4 class="font-bold text-white text-xs">${txn.name}</h4>
                            <span class="text-[9px] text-gray-500">${this.formatDate(txn.date).split(',')[0]}</span>
                        </div>
                        <span class="px-2 py-0.5 rounded text-[9px] font-bold ${statusClass}">${txn.status}</span>
                    </div>
                    <div class="flex justify-between items-center mt-2.5 pt-2 border-t border-slate-800/40">
                        <div class="flex flex-col text-[10px] text-gray-400 gap-0.5">
                            <div>Amount: <span class="text-white font-medium">${this.formatCurrency(txn.amount)}</span></div>
                            <div>Net: <span class="text-emerald-400 font-bold">${this.formatCurrency(txn.net)}</span></div>
                        </div>
                        <div class="flex flex-col items-end gap-1.5">
                            ${typePill}
                            ${badgeHTML}
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    },

    async syncBankTransactions() {
        if (!this.apiKey) return;
        this.showToast('Forçando sincronização bancária via Open Finance...', 'success');
        const res = await this.fetchApi('/integracoes/bancos/sincronizar', {
            method: 'POST'
        });
        if (res) {
            this.showToast('Sincronização bancária efetuada com sucesso!', 'success');
            if (this.currentView === 'finances') {
                this.loadFinances();
            } else if (this.currentView === 'dashboard') {
                this.loadDashboard();
            }
        }
    },

    async connectSandboxBank() {
        if (!this.apiKey) {
            this.showToast('Please set your X-API-Key in the topbar first.', 'warning');
            return;
        }

        // Set up selected platform name
        this.selectedPlatform = 'PLUGGY_SANDBOX';
        document.getElementById('wizard-platform-title').textContent = 'Pluggy Sandbox (Mock)';
        
        // Dynamic layout for Sandbox terminal in step 2
        const container = document.getElementById('form-credentials-container');
        container.innerHTML = `
            <div class="space-y-2 text-left">
                <h4 class="text-xs font-bold text-white uppercase tracking-wider mb-2">⚡ Didactic Sandbox Tunnel</h4>
                <p class="text-[10px] text-gray-400 leading-normal">
                    Establishing a simulated Open Finance handshake. Observe the live developer logs below:
                </p>
            </div>
        `;

        // Switch to Step 2
        this.setWizardStep(2);
        
        // Show terminal log
        const logTerm = document.getElementById('sandbox-didactic-handshake-log');
        logTerm.classList.remove('hidden');
        logTerm.innerHTML = '';

        const appendLog = (text, delay) => {
            return new Promise(resolve => {
                setTimeout(() => {
                    logTerm.innerHTML += `<div class="animate-fade-in"><span class="text-gray-500">[${new Date().toLocaleTimeString()}]</span> ${text}</div>`;
                    logTerm.scrollTop = logTerm.scrollHeight;
                    resolve();
                }, delay);
            });
        };

        await appendLog('📡 [CONNECT] Requesting Open Finance handshake with Celcoin/Pluggy Gateway...', 100);
        await appendLog('🔒 [SECURITY] Initializing TLS 1.3 encrypted tunnel...', 300);
        await appendLog('🔑 [AUTH] Exchanging public OAuth exchange code for access_token...', 300);
        await appendLog('🤝 [HANDSHAKE] Bidirectional connection with Pluggy Mock active.', 300);
        await appendLog('💾 [DB] Seeding 6 fake didactic transactions (Pix, Stripe, Xero, etc)...', 400);

        try {
            const res = await this.fetchApi('/integracoes/bancos/sandbox-conectar', {
                method: 'POST'
            });

            if (res) {
                await appendLog('✨ [SUCCESS] Sandbox accounts synchronized successfully!', 300);
                setTimeout(() => {
                    this.showToast('Sandbox connected successfully!', 'success');
                    this.loadWizardConnections();
                    this.setWizardStep(3);
                    this.loadFinances();
                    if (this.currentView === 'dashboard') this.loadDashboard();
                }, 1000);
            } else {
                await appendLog('❌ [ERROR] Failed to seed mock database transactions.', 300);
            }
        } catch (err) {
            await appendLog(`❌ [FATAL] Exception occurred: ${err.message || err}`, 300);
        }
    },

    async simulateSandboxTransaction() {
        if (!this.apiKey) {
            this.showToast('Please set your X-API-Key in the topbar first.', 'warning');
            return;
        }

        const display = document.getElementById('simulator-status-display');
        display.classList.remove('hidden');
        display.innerHTML = '⚡ Simulating Pix receipt webhook from Asaas...';

        const appendDisplay = (text, delay) => {
            return new Promise(resolve => {
                setTimeout(() => {
                    display.innerHTML += `\n${text}`;
                    display.scrollTop = display.scrollHeight;
                    resolve();
                }, delay);
            });
        };

        try {
            const res = await this.fetchApi('/integracoes/bancos/sandbox-simular', {
                method: 'POST'
            });

            if (res && res.status === 'success') {
                await appendDisplay(`🟢 Webhook received: Invoice #${res.transaction_id} paid via PIX!`, 300);
                await appendDisplay(`📦 Match Inventory: Searching SKU/Name matching '${res.product_name}'...`, 400);
                await appendDisplay(`📉 Stock Update: Decremented ${res.quantity_sold} unit(s) of '${res.product_name}'.`, 400);
                await appendDisplay(`💸 Financial Adapter: Logged bank transaction of BRL ${res.total_value} (Net: BRL ${res.net_value.toFixed(2)}, Fee: BRL ${res.fee_value.toFixed(2)}).`, 400);
                await appendDisplay(`✨ Success! The inventory & accounting loop completed autonomously in 1.2s.`, 300);

                this.showToast(`Simulated sale of ${res.product_name}!`, 'success');
                
                if (this.currentView === 'finances') this.loadFinances();
                if (this.currentView === 'dashboard') this.loadDashboard();
            } else {
                display.innerHTML += '\n🔴 Simulation failed. Please check if you have products registered.';
            }
        } catch (err) {
            display.innerHTML += `\n🔴 Fatal error: ${err.message || err}`;
        }
    },

    toggleAuthView(view) {
        const loginCard = document.getElementById('auth-login-card');
        const signupCard = document.getElementById('auth-signup-card');
        if (view === 'signup') {
            if (loginCard) loginCard.classList.add('hidden');
            if (signupCard) signupCard.classList.remove('hidden');
        } else {
            if (signupCard) signupCard.classList.add('hidden');
            if (loginCard) loginCard.classList.remove('hidden');
        }
    },

    async authLogin(event) {
        event.preventDefault();
        const email = document.getElementById('login-email').value.trim();
        const password = document.getElementById('login-password').value;

        try {
            const res = await fetch('/api/v1/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();

            if (res.ok && data.status === 'success') {
                this.apiKey = data.api_key;
                this.tenantType = data.tenant_type || 'corporativo';
                localStorage.setItem('textstock_api_key', data.api_key);
                localStorage.setItem('textstock_tenant_type', this.tenantType);
                localStorage.setItem('textstock_user_name', data.user.name);
                localStorage.setItem('textstock_user_business', data.user.nome_empresa);

                document.getElementById('user-name').textContent = data.user.name;
                document.getElementById('user-business').textContent = data.user.nome_empresa;

                document.getElementById('auth-overlay').classList.add('hidden');
                document.getElementById('user-display').classList.remove('hidden');
                document.getElementById('btn-logout').classList.remove('hidden');

                this.adjustUIForTenantType();
                this.showToast('Login efetuado com sucesso!', 'success');
                this.loadSettings();
            } else {
                this.showToast(data.error || 'E-mail ou senha incorretos.', 'error');
            }
        } catch (err) {
            this.showToast('Erro ao conectar ao servidor de autenticação.', 'error');
        }
    },

    async authSignup(event) {
        event.preventDefault();
        const name = document.getElementById('signup-name').value.trim();
        const email = document.getElementById('signup-email').value.trim();
        const nome_empresa = document.getElementById('signup-business').value.trim();
        const password = document.getElementById('signup-password').value;
        const tenant_type = document.getElementById('signup-tenant-type').value;

        try {
            const res = await fetch('/api/v1/auth/signup', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, email, nome_empresa, password, tenant_type })
            });
            const data = await res.json();

            if (res.ok && data.status === 'success') {
                this.apiKey = data.api_key;
                this.tenantType = data.tenant_type || 'corporativo';
                localStorage.setItem('textstock_api_key', data.api_key);
                localStorage.setItem('textstock_tenant_type', this.tenantType);
                localStorage.setItem('textstock_user_name', data.user.name);
                localStorage.setItem('textstock_user_business', data.user.nome_empresa);

                document.getElementById('user-name').textContent = data.user.name;
                document.getElementById('user-business').textContent = data.user.nome_empresa;

                document.getElementById('auth-overlay').classList.add('hidden');
                document.getElementById('user-display').classList.remove('hidden');
                document.getElementById('btn-logout').classList.remove('hidden');

                this.adjustUIForTenantType();
                this.showToast('Conta criada com sucesso!', 'success');
                this.loadSettings();
            } else {
                this.showToast(data.error || 'Erro ao realizar cadastro.', 'error');
            }
        } catch (err) {
            this.showToast('Erro ao conectar ao servidor de autenticação.', 'error');
        }
    },

    logout() {
        localStorage.removeItem('textstock_api_key');
        localStorage.removeItem('textstock_tenant_type');
        localStorage.removeItem('textstock_user_name');
        localStorage.removeItem('textstock_user_business');
        this.apiKey = '';
        this.tenantType = 'corporativo';

        document.getElementById('login-email').value = '';
        document.getElementById('login-password').value = '';
        if (document.getElementById('signup-name')) {
            document.getElementById('signup-name').value = '';
            document.getElementById('signup-email').value = '';
            document.getElementById('signup-business').value = '';
            document.getElementById('signup-password').value = '';
        }

        document.getElementById('auth-overlay').classList.remove('hidden');
        document.getElementById('user-display').classList.add('hidden');
        document.getElementById('btn-logout').classList.add('hidden');
        
        this.adjustUIForTenantType();
        this.toggleAuthView('login');
        this.navigate('dashboard');
        this.showToast('Sessão encerrada com sucesso.', 'warning');
    },

    showToast(message, type = 'error') {
        const container = document.getElementById('toast-container');
        const id = 'toast-' + Date.now();
        
        const styleConfig = {
            error: { bg: 'bg-slate-900', border: 'border-red-500/50', icon: 'fa-circle-xmark text-red-500 text-xl' },
            success: { bg: 'bg-slate-900', border: 'border-green-500/50', icon: 'fa-circle-check text-green-500 text-xl' },
            warning: { bg: 'bg-slate-900', border: 'border-yellow-500/50', icon: 'fa-triangle-exclamation text-yellow-500 text-xl' }
        };
        const st = styleConfig[type];

        const toast = document.createElement('div');
        toast.id = id;
        toast.className = `flex items-center gap-3 px-5 py-4 rounded-xl border shadow-2xl shadow-black/50 transform transition-all duration-300 translate-x-full opacity-0 ${st.bg} ${st.border} min-w-[300px]`;
        toast.innerHTML = `
            <i class="fa-solid ${st.icon}"></i>
            <p class="text-sm font-medium text-white">${message}</p>
        `;
        
        container.appendChild(toast);
        
        requestAnimationFrame(() => {
            toast.classList.remove('translate-x-full', 'opacity-0');
        });

        setTimeout(() => {
            toast.classList.add('translate-x-full', 'opacity-0');
            setTimeout(() => toast.remove(), 300);
        }, 4500);
    },

    setSignupType(type) {
        const input = document.getElementById('signup-tenant-type');
        if (input) input.value = type;

        const btnCorp = document.getElementById('signup-type-corp');
        const btnPers = document.getElementById('signup-type-pers');
        const lblEmail = document.getElementById('lbl-signup-email');
        const lblBusiness = document.getElementById('lbl-signup-business');
        const inputBusiness = document.getElementById('signup-business');

        if (type === 'corporativo') {
            if (btnCorp) btnCorp.className = 'py-2 text-[10px] font-bold rounded-lg transition-all bg-indigo-600 text-white shadow-md';
            if (btnPers) btnPers.className = 'py-2 text-[10px] font-bold rounded-lg transition-all text-gray-400 hover:text-white';
            if (lblEmail) lblEmail.textContent = 'E-mail Comercial';
            if (lblBusiness) lblBusiness.textContent = 'Nome da Empresa / Loja';
            if (inputBusiness) inputBusiness.placeholder = 'Minha Loja de Roupas LTDA';
        } else {
            if (btnPers) btnPers.className = 'py-2 text-[10px] font-bold rounded-lg transition-all bg-indigo-600 text-white shadow-md';
            if (btnCorp) btnCorp.className = 'py-2 text-[10px] font-bold rounded-lg transition-all text-gray-400 hover:text-white';
            if (lblEmail) lblEmail.textContent = 'E-mail';
            if (lblBusiness) lblBusiness.textContent = 'Identificador de Finanças';
            if (inputBusiness) inputBusiness.placeholder = 'Minhas Finanças Pessoais';
        }
    },

    adjustUIForTenantType() {
        const isPessoal = this.tenantType === 'pessoal';
        const btnInventory = document.getElementById('nav-inventory');
        const alertCard = document.getElementById('card-alerts');
        const kpiContainer = document.querySelector('#view-dashboard .grid');
        const personalReportCard = document.getElementById('settings-pessoal-report-card');

        // Dynamic elements adjust
        if (isPessoal) {
            if (btnInventory) btnInventory.classList.add('hidden');
            if (alertCard) alertCard.classList.add('hidden');
            if (personalReportCard) personalReportCard.classList.remove('hidden');
            if (kpiContainer) {
                kpiContainer.classList.remove('md:grid-cols-4');
                kpiContainer.classList.add('md:grid-cols-3');
            }

            // Remap labels for personal context
            const kpiRev = document.querySelector('[data-i18n="kpi_revenue"]');
            if (kpiRev) kpiRev.textContent = this.lang === 'pt' ? 'Entradas / Receitas' : 'Total Income';
            
            const kpiProf = document.querySelector('[data-i18n="kpi_profit"]');
            if (kpiProf) kpiProf.textContent = this.lang === 'pt' ? 'Saldo Líquido / Economias' : 'Net Savings';

            const kpiCosts = document.querySelector('[data-i18n="kpi_costs"]');
            if (kpiCosts) kpiCosts.textContent = this.lang === 'pt' ? 'Despesas Totais' : 'Total Expenses';
        } else {
            if (btnInventory) btnInventory.classList.remove('hidden');
            if (alertCard) alertCard.classList.remove('hidden');
            if (personalReportCard) personalReportCard.classList.add('hidden');
            const previewBox = document.getElementById('report-preview-box');
            if (previewBox) previewBox.classList.add('hidden');
            if (kpiContainer) {
                kpiContainer.classList.remove('md:grid-cols-3');
                kpiContainer.classList.add('md:grid-cols-4');
            }

            // Restore business context labels
            const kpiRev = document.querySelector('[data-i18n="kpi_revenue"]');
            if (kpiRev) kpiRev.textContent = this.translate('kpi_revenue');
            
            const kpiProf = document.querySelector('[data-i18n="kpi_profit"]');
            if (kpiProf) kpiProf.textContent = this.translate('kpi_profit');

            const kpiCosts = document.querySelector('[data-i18n="kpi_costs"]');
            if (kpiCosts) kpiCosts.textContent = this.translate('kpi_costs');
        }
    },

    async previewMonthlyReport() {
        const box = document.getElementById('report-preview-box');
        if (box) {
            box.classList.remove('hidden');
            box.innerHTML = `<div class="flex items-center gap-2"><i class="fa-solid fa-spinner fa-spin text-indigo-400 text-xs"></i> <span>Compilando relatório...</span></div>`;
        }

        const data = await this.fetchApi('/tenant/settings/relatorio-teste');
        if (data && data.report) {
            if (box) {
                // Formata o markdown simples para exibição limpa no box HTML
                const formatted = data.report
                    .replace(/\*(.*?)\*/g, '<strong class="text-white font-bold">$1</strong>')
                    .replace(/\n/g, '<br>');
                box.innerHTML = formatted;
            }
            this.showToast('Relatório panorama compilado com sucesso!', 'success');
        } else {
            if (box) {
                box.innerHTML = `<span class="text-red-400">Falha ao gerar relatório panorama. Verifique sua conexão com o servidor.</span>`;
            }
        }
    }
};

document.addEventListener('DOMContentLoaded', () => app.init());
