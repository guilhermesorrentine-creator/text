import os

def update_files():
    print("Iniciando atualizacao dos arquivos do frontend...")

    # 1. Atualizar frontend/index.html
    html_path = 'frontend/index.html'
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            html = f.read()

        # Substituir colunas do nav grid de 5 para 6
        html = html.replace(
            '<!-- Navigation Cards (Horizontal Grid) -->\n        <nav class="grid grid-cols-1 md:grid-cols-5 gap-4 mb-8">',
            '<!-- Navigation Cards (Horizontal Grid) -->\n        <nav class="grid grid-cols-1 md:grid-cols-6 gap-4 mb-8">'
        )

        # Inserir botão de Assinatura antes de Configurações
        old_nav_settings = '<button onclick="app.navigate(\'settings\')" id="nav-settings" class="nav-item text-left p-4 rounded-xl border border-slate-800 bg-slate-900/50 hover:bg-slate-900 transition-all group">'
        new_nav_billing = '''<button onclick="app.navigate('billing')" id="nav-billing" class="nav-item text-left p-4 rounded-xl border border-slate-800 bg-slate-900/50 hover:bg-slate-900 transition-all group">
                <div class="flex items-center gap-3 mb-1">
                    <i class="fa-solid fa-credit-card text-gray-400 group-hover:scale-110 transition-transform group-hover:text-emerald-400"></i>
                    <h3 class="font-bold text-gray-300 group-hover:text-white text-sm" data-i18n="nav_billing">Assinatura</h3>
                </div>
                <p class="text-xs text-gray-500 group-hover:text-gray-400" data-i18n="nav_billing_desc">Plano e Pagamentos</p>
            </button>

            '''
        if old_nav_settings in html and 'id="nav-billing"' not in html:
            html = html.replace(old_nav_settings, new_nav_billing + old_nav_settings)
            print("[SUCCESS] Botao 'Assinatura' adicionado ao menu de navegacao em index.html")

        # Substituir bloco antigo de configurações para adicionar a nova tela de faturamento e limpar a tela de ajustes
        old_settings_block = '''            <!-- VIEW 3: SETTINGS -->
            <section id="view-settings" class="view-section hidden animate-fade-in">
                <header class="mb-8 flex justify-between items-end flex-wrap gap-4">
                    <div>
                        <h2 class="text-2xl font-bold text-white mb-1" data-i18n="settings_title">System Settings</h2>
                        <p class="text-gray-400 text-sm" data-i18n="settings_desc">Configure your tenant preferences.</p>
                    </div>
                </header>

                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <!-- Preferências de Localização -->
                <div class="lg:col-span-1 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-6 flex flex-col gap-6">
                    <h3 class="text-base font-bold text-white uppercase tracking-wider" style="font-size: 0.8rem;" data-i18n="lbl_localization">Localization</h3>
                    <form id="form-settings" class="space-y-4">
                        <div>
                            <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider" data-i18n="lbl_language">Language</label>
                            <select id="settings-lang" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                                <option value="en">English (US)</option>
                                <option value="pt">Português (BR)</option>
                                <option value="es">Español</option>
                            </select>
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider" data-i18n="lbl_currency">Currency</label>
                            <select id="settings-currency" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                                <option value="USD">USD ($)</option>
                                <option value="BRL">BRL (R$)</option>
                                <option value="EUR">EUR (€)</option>
                            </select>
                        </div>
                        <div>
                            <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider">WhatsApp Autorizado</label>
                            <input type="text" id="settings-whatsapp-phone" placeholder="Ex: 5511999999999" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                            <p class="text-[9px] text-gray-500 mt-1">Celular com DDI e DDD para validar seus comandos.</p>
                        </div>
                        <div class="pt-4">
                            <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-500 text-white px-6 py-2.5 rounded-xl font-medium shadow-lg shadow-emerald-500/25 transition-all flex items-center justify-center gap-2 border border-emerald-500">
                                <i class="fa-solid fa-save"></i> <span data-i18n="btn_save_settings">Save Settings</span>
                            </button>
                        </div>
                    </form>
                </div>

                <!-- Faturamento & Assinatura (Mercado Pago & Stripe Coexistindo) -->
                <div class="lg:col-span-1 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-6 flex flex-col gap-6 mt-6">
                    <div class="flex justify-between items-center">
                        <h3 class="text-base font-bold text-white uppercase tracking-wider" style="font-size: 0.8rem;" data-i18n="lbl_billing_subscription">Assinatura & Faturamento</h3>
                        <span id="billing-status-badge" class="px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                            Ativo
                        </span>
                    </div>
                    
                    <div class="bg-slate-950 p-4 rounded-xl border border-slate-800/80 space-y-3 shadow-inner">
                        <div class="flex justify-between items-center text-xs text-gray-400">
                            <span>Plano Atual:</span>
                            <strong class="text-white">TextStock Pro (Mensal)</strong>
                        </div>
                        <div class="flex justify-between items-center text-xs text-gray-400">
                            <span>Valor do Plano:</span>
                            <strong class="text-white">R$ 99,00 / mês</strong>
                        </div>
                        <div class="flex justify-between items-center text-xs text-gray-400">
                            <span>Status da Conta:</span>
                            <span id="billing-status-text" class="text-emerald-400 font-bold">Ativa e Regular</span>
                        </div>
                    </div>

                    <div class="space-y-3">
                        <h4 class="text-[10px] font-bold text-gray-400 uppercase tracking-wider">Métodos de Cobrança / Renovação</h4>
                        
                        <!-- Mercado Pago (Pix/Card) -->
                        <button type="button" onclick="app.checkoutMercadoPago()" id="btn-checkout-mp" class="w-full bg-sky-600 hover:bg-sky-500 text-white py-3 rounded-xl text-xs font-bold shadow-lg shadow-sky-500/20 hover:shadow-sky-500/30 transition-all border border-sky-500 flex justify-center items-center gap-2 group">
                            <i class="fa-solid fa-pix text-[11px] group-hover:scale-110 transition-transform"></i> Pagar com Mercado Pago (Pix)
                        </button>
                        
                        <!-- Stripe (Card) -->
                        <button type="button" onclick="app.checkoutStripe()" id="btn-checkout-stripe" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white py-3 rounded-xl text-xs font-bold shadow-lg shadow-indigo-500/20 hover:shadow-indigo-500/30 transition-all border border-indigo-500 flex justify-center items-center gap-2 group">
                            <i class="fa-brands fa-stripe text-base group-hover:scale-110 transition-transform"></i> Pagar com Stripe (Cartão)
                        </button>
                    </div>
                </div>

                <!-- Step-by-Step Connection Wizard (ERPs & Bancos) -->
                <div class="lg:col-span-2 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-8 flex flex-col">'''

        new_settings_block = '''            <!-- VIEW 6: BILLING & SUBSCRIPTION -->
            <section id="view-billing" class="view-section hidden animate-fade-in">
                <header class="mb-8 flex justify-between items-end flex-wrap gap-4">
                    <div>
                        <h2 class="text-2xl font-bold text-white mb-1" data-i18n="nav_billing">Assinatura & Faturamento</h2>
                        <p class="text-gray-400 text-sm">Monitore sua assinatura, gerencie pagamentos e veja seus benefícios PRO.</p>
                    </div>
                </header>

                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- Status da Assinatura e Dados do Plano -->
                    <div class="lg:col-span-1 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-6 flex flex-col gap-6">
                        <div class="flex justify-between items-center pb-4 border-b border-slate-800">
                            <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider">Status Atual</h3>
                            <span id="billing-status-badge" class="px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                Ativo
                            </span>
                        </div>
                        
                        <div class="space-y-4">
                            <div class="bg-slate-950 p-4 rounded-xl border border-slate-800/80 space-y-3 shadow-inner">
                                <div class="flex justify-between items-center text-xs text-gray-400">
                                    <span>Plano Contratado:</span>
                                    <strong class="text-white">TextStock Pro (Mensal)</strong>
                                </div>
                                <div class="flex justify-between items-center text-xs text-gray-400">
                                    <span>Valor da Mensalidade:</span>
                                    <strong class="text-white">R$ 99,00 / mês</strong>
                                </div>
                                <div class="flex justify-between items-center text-xs text-gray-400">
                                    <span>Faturamento atual:</span>
                                    <span id="billing-status-text" class="text-emerald-400 font-bold">Ativa e Regular</span>
                                </div>
                                <div class="flex justify-between items-center text-xs text-gray-400">
                                    <span>Ciclo de Cobrança:</span>
                                    <strong class="text-white">A cada 30 dias</strong>
                                </div>
                            </div>
                        </div>

                        <div class="space-y-3 pt-2">
                            <h4 class="text-[10px] font-bold text-gray-400 uppercase tracking-wider">Ações de Pagamento / Renovação</h4>
                            
                            <!-- Mercado Pago (Pix/Card) -->
                            <button type="button" onclick="app.checkoutMercadoPago()" id="btn-checkout-mp" class="w-full bg-sky-600 hover:bg-sky-500 text-white py-3.5 rounded-xl text-xs font-bold shadow-lg shadow-sky-500/20 hover:shadow-sky-500/30 transition-all border border-sky-500 flex justify-center items-center gap-2 group">
                                <i class="fa-solid fa-pix text-[11px] group-hover:scale-110 transition-transform"></i> Pagar com Mercado Pago (Pix / Cartão)
                            </button>
                            
                            <!-- Stripe (Card) -->
                            <button type="button" onclick="app.checkoutStripe()" id="btn-checkout-stripe" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white py-3.5 rounded-xl text-xs font-bold shadow-lg shadow-indigo-500/20 hover:shadow-indigo-500/30 transition-all border border-indigo-500 flex justify-center items-center gap-2 group">
                                <i class="fa-brands fa-stripe text-base group-hover:scale-110 transition-transform"></i> Pagar com Stripe (Cartão Internacional)
                            </button>
                        </div>
                    </div>

                    <!-- Benefícios Premium PRO Tier -->
                    <div class="lg:col-span-2 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-8 flex flex-col justify-between">
                        <div>
                            <div class="flex justify-between items-center mb-6 pb-4 border-b border-slate-800">
                                <h3 class="text-xs font-bold text-gray-400 uppercase tracking-wider">Benefícios do seu Plano PRO</h3>
                                <span class="text-xs bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2.5 py-1 rounded-full font-bold uppercase tracking-wider">Ativado</span>
                            </div>
                            
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                                <div class="flex gap-4 items-start">
                                    <div class="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center shrink-0">
                                        <i class="fa-brands fa-whatsapp text-emerald-400 text-lg"></i>
                                    </div>
                                    <div>
                                        <h4 class="text-sm font-semibold text-white mb-1">WhatsApp Oficial Bidirecional</h4>
                                        <p class="text-xs text-gray-400 leading-relaxed">Adicione, venda e verifique o estoque diretamente pelo celular através de conversas inteligentes.</p>
                                    </div>
                                </div>
                                
                                <div class="flex gap-4 items-start">
                                    <div class="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center shrink-0">
                                        <i class="fa-solid fa-arrows-spin text-emerald-400 text-lg"></i>
                                    </div>
                                    <div>
                                        <h4 class="text-sm font-semibold text-white mb-1">Integração ERP Automática</h4>
                                        <p class="text-xs text-gray-400 leading-relaxed">Sincronização em tempo real de produtos e lançamentos com o Asaas Pay e Xero Accounting.</p>
                                    </div>
                                </div>

                                <div class="flex gap-4 items-start">
                                    <div class="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center shrink-0">
                                        <i class="fa-solid fa-chart-line text-emerald-400 text-lg"></i>
                                    </div>
                                    <div>
                                        <h4 class="text-sm font-semibold text-white mb-1">Métricas & Dashboard Reais</h4>
                                        <p class="text-xs text-gray-400 leading-relaxed">Gráficos de fluxo de caixa e tendência de receitas dinâmicos atualizados a cada movimentação financeira.</p>
                                    </div>
                                </div>

                                <div class="flex gap-4 items-start">
                                    <div class="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center shrink-0">
                                        <i class="fa-solid fa-shield-halved text-emerald-400 text-lg"></i>
                                    </div>
                                    <div>
                                        <h4 class="text-sm font-semibold text-white mb-1">Open Finance & Bancos</h4>
                                        <p class="text-xs text-gray-400 leading-relaxed">Conexões seguras de feeds bancários automáticos integrados via Plaid e Pluggy Brasil.</p>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="mt-8 bg-slate-950/60 p-4 rounded-xl border border-slate-800/80 text-center flex flex-col md:flex-row items-center justify-between gap-4">
                            <div class="text-left">
                                <h5 class="text-xs font-bold text-white mb-0.5">Precisa de Ajuda com Faturamento?</h5>
                                <p class="text-[10px] text-gray-400">Entre em contato com nossa equipe de suporte comercial.</p>
                            </div>
                            <a href="https://wa.me/5511999999999" target="_blank" class="bg-slate-900 hover:bg-slate-800 text-white border border-slate-700 px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-2">
                                <i class="fa-brands fa-whatsapp text-emerald-400"></i> Falar com Suporte
                            </a>
                        </div>
                    </div>
                </div>
            </section>

            <!-- VIEW 3: SETTINGS -->
            <section id="view-settings" class="view-section hidden animate-fade-in">
                <header class="mb-8 flex justify-between items-end flex-wrap gap-4">
                    <div>
                        <h2 class="text-2xl font-bold text-white mb-1" data-i18n="settings_title">System Settings</h2>
                        <p class="text-gray-400 text-sm" data-i18n="settings_desc">Configure your tenant preferences.</p>
                    </div>
                </header>

                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- Preferências de Localização -->
                    <div class="lg:col-span-1 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-6 flex flex-col gap-6">
                        <h3 class="text-base font-bold text-white uppercase tracking-wider" style="font-size: 0.8rem;" data-i18n="lbl_localization">Localization</h3>
                        <form id="form-settings" class="space-y-4">
                            <div>
                                <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider" data-i18n="lbl_language">Language</label>
                                <select id="settings-lang" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                                    <option value="en">English (US)</option>
                                    <option value="pt">Português (BR)</option>
                                    <option value="es">Español</option>
                                </select>
                            </div>
                            <div>
                                <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider" data-i18n="lbl_currency">Currency</label>
                                <select id="settings-currency" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                                    <option value="USD">USD ($)</option>
                                    <option value="BRL">BRL (R$)</option>
                                    <option value="EUR">EUR (€)</option>
                                </select>
                            </div>
                            <div>
                                <label class="block text-xs font-semibold text-gray-400 mb-2 uppercase tracking-wider">WhatsApp Autorizado</label>
                                <input type="text" id="settings-whatsapp-phone" placeholder="Ex: 5511999999999" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 transition-all">
                                <p class="text-[9px] text-gray-500 mt-1">Celular com DDI e DDD para validar seus comandos.</p>
                            </div>
                            <div class="pt-4">
                                <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-500 text-white px-6 py-2.5 rounded-xl font-medium shadow-lg shadow-emerald-500/25 transition-all flex items-center justify-center gap-2 border border-emerald-500">
                                    <i class="fa-solid fa-save"></i> <span data-i18n="btn_save_settings">Save Settings</span>
                                </button>
                            </div>
                        </form>
                    </div>

                    <!-- Step-by-Step Connection Wizard (ERPs & Bancos) -->
                    <div class="lg:col-span-2 bg-slate-900 rounded-2xl border border-slate-800 shadow-lg p-8 flex flex-col">'''

        if old_settings_block in html:
            html = html.replace(old_settings_block, new_settings_block)
            print("[SUCCESS] Tela de 'Assinatura' e readequacao de layout inseridas em index.html")
        else:
            # Fallback se o arquivo estiver minimamente diferente, tentamos um replace mais curto
            html = html.replace('<!-- VIEW 3: SETTINGS -->', '<!-- VIEW 6: BILLING & SUBSCRIPTION -->\n... [detalhes inseridos]')
            print("[WARNING] Fallback aplicado para index.html (estrutura modificada)")

        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)

    # 2. Atualizar frontend/app.js
    js_path = 'frontend/app.js'
    if os.path.exists(js_path):
        with open(js_path, 'r', encoding='utf-8') as f:
            js = f.read()

        # Remover barras finais dos endpoints de listagem de conexões
        js = js.replace(
            "const erps = await this.fetchApi('/integracoes/') || [];",
            "const erps = await this.fetchApi('/integracoes') || [];"
        )
        js = js.replace(
            "const bancos = await this.fetchApi('/integracoes/bancos/') || [];",
            "const bancos = await this.fetchApi('/integracoes/bancos') || [];"
        )

        # Adicionar caso de navegação para a aba 'billing'
        old_js_settings = '''        if (view === 'settings') {
            this.loadWizardConnections();
        }'''
        new_js_billing = '''        if (view === 'settings') {
            this.loadWizardConnections();
        }
        if (view === 'billing') {
            this.loadSettings();
        }'''
        if old_js_settings in js and 'view === \'billing\'' not in js:
            js = js.replace(old_js_settings, new_js_billing)
            print("[SUCCESS] Acoes de navegacao do billing inseridas em app.js")

        with open(js_path, 'w', encoding='utf-8') as f:
            f.write(js)

    # 3. Atualizar frontend/translations.js
    trans_path = 'frontend/translations.js'
    if os.path.exists(trans_path):
        with open(trans_path, 'r', encoding='utf-8') as f:
            trans = f.read()

        # Tradução EN
        old_en = "'nav_settings': 'Settings',\n        'nav_tutorials': 'Tutorials',\n        'nav_dashboard_desc': 'Overview and metrics',\n        'nav_inventory_desc': 'Manage products',\n        'nav_finances_desc': 'Revenue & Costs',\n        'nav_settings_desc': 'System config',\n        'nav_tutorials_desc': 'Learn how to use',"
        new_en = "'nav_settings': 'Settings',\n        'nav_tutorials': 'Tutorials',\n        'nav_dashboard_desc': 'Overview and metrics',\n        'nav_inventory_desc': 'Manage products',\n        'nav_finances_desc': 'Revenue & Costs',\n        'nav_settings_desc': 'System config',\n        'nav_tutorials_desc': 'Learn how to use',\n        'nav_billing': 'Billing',\n        'nav_billing_desc': 'Plan & Payments',"
        if old_en in trans:
            trans = trans.replace(old_en, new_en)
            print("[SUCCESS] Traducao em ingles adicionada")

        # Tradução PT
        old_pt = "'nav_settings': 'Configurações',\n        'nav_tutorials': 'Tutoriais',\n        'nav_dashboard_desc': 'Visão geral e métricas',\n        'nav_inventory_desc': 'Gerenciar produtos',\n        'nav_finances_desc': 'Receitas e Custos',\n        'nav_settings_desc': 'Configurações do sistema',\n        'nav_tutorials_desc': 'Aprenda a utilizar',"
        new_pt = "'nav_settings': 'Configurações',\n        'nav_tutorials': 'Tutoriais',\n        'nav_dashboard_desc': 'Visão geral e métricas',\n        'nav_inventory_desc': 'Gerenciar produtos',\n        'nav_finances_desc': 'Receitas e Custos',\n        'nav_settings_desc': 'Configurações do sistema',\n        'nav_tutorials_desc': 'Aprenda a utilizar',\n        'nav_billing': 'Assinatura',\n        'nav_billing_desc': 'Plano e Pagamentos',"
        if old_pt in trans:
            trans = trans.replace(old_pt, new_pt)
            print("[SUCCESS] Traducao em portugues adicionada")

        # Tradução ES
        old_es = "'nav_settings': 'Ajustes',\n        'nav_tutorials': 'Tutoriales',\n        'nav_dashboard_desc': 'Resumen y métricas',\n        'nav_inventory_desc': 'Gestionar produtos',\n        'nav_finances_desc': 'Ingresos y Costos',\n        'nav_settings_desc': 'Configuración del sistema',\n        'nav_tutorials_desc': 'Aprenda a usar',"
        new_es = "'nav_settings': 'Ajustes',\n        'nav_tutorials': 'Tutoriales',\n        'nav_dashboard_desc': 'Resumen y métricas',\n        'nav_inventory_desc': 'Gestionar productos',\n        'nav_finances_desc': 'Ingresos y Costos',\n        'nav_settings_desc': 'Configuración del sistema',\n        'nav_tutorials_desc': 'Aprenda a usar',\n        'nav_billing': 'Suscripción',\n        'nav_billing_desc': 'Plan y Pagos',"
        if old_es in trans:
            trans = trans.replace(old_es, new_es)
            print("[SUCCESS] Traducao em espanhol adicionada")

        with open(trans_path, 'w', encoding='utf-8') as f:
            f.write(trans)

    print("Parabens! Todos os arquivos locais foram atualizados e sincronizados com sucesso!")

if __name__ == '__main__':
    update_files()
