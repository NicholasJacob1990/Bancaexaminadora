// Main JavaScript for Banca Examinadora Virtual Frontend

// Global variables
let currentExaminador = null;
let uploadProgress = 0;

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            const bsAlert = new bootstrap.Alert(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        });
    }, 5000);
    
    // Initialize form validation
    initializeFormValidation();
    
    // Initialize AJAX handlers
    initializeAjaxHandlers();
}

// Form validation
function initializeFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
}

// AJAX handlers
function initializeAjaxHandlers() {
    // Setup CSRF token for AJAX requests
    const csrfToken = document.querySelector('meta[name=csrf-token]');
    if (csrfToken) {
        $.ajaxSetup({
            beforeSend: function(xhr, settings) {
                if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                    xhr.setRequestHeader("X-CSRFToken", csrfToken.getAttribute('content'));
                }
            }
        });
    }
}

// System functions
function verificarSistema() {
    showLoading('Verificando sistema...');
    
    fetch('/api/sistema/verificar', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showAlert('success', 'Sistema verificado com sucesso!', data.message);
        } else {
            showAlert('error', 'Erro na verificação do sistema', data.error);
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('error', 'Erro de conexão', 'Não foi possível verificar o sistema.');
        console.error('Error:', error);
    });
}

function atualizarBancos() {
    if (!confirm('Deseja atualizar todos os bancos vetoriais? Esta operação pode demorar alguns minutos.')) {
        return;
    }
    
    showLoading('Atualizando bancos vetoriais...');
    
    fetch('/api/sistema/atualizar-bancos', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            showAlert('success', 'Bancos atualizados!', 'Todos os bancos vetoriais foram atualizados com sucesso.');
            // Reload page to show updated stats
            setTimeout(() => window.location.reload(), 2000);
        } else {
            showAlert('error', 'Erro na atualização', data.error);
        }
    })
    .catch(error => {
        hideLoading();
        showAlert('error', 'Erro de conexão', 'Não foi possível atualizar os bancos.');
        console.error('Error:', error);
    });
}

function mostrarAjuda() {
    const helpModal = new bootstrap.Modal(document.getElementById('helpModal') || createHelpModal());
    helpModal.show();
}

function createHelpModal() {
    const modalHtml = `
        <div class="modal fade" id="helpModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="bi bi-question-circle-fill me-2"></i>
                            Ajuda - Banca Examinadora Virtual
                        </h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="row">
                            <div class="col-md-6">
                                <h6><i class="bi bi-person-plus-fill text-primary me-1"></i>Criar Examinador</h6>
                                <ul class="small">
                                    <li>Defina nome e área de especialidade</li>
                                    <li>Configure estilo e nível de rigor</li>
                                    <li>Adicione bibliografia e critérios</li>
                                    <li>Personalize pesos e preferências</li>
                                </ul>
                            </div>
                            <div class="col-md-6">
                                <h6><i class="bi bi-upload text-success me-1"></i>Upload de Materiais</h6>
                                <ul class="small">
                                    <li>Suporte a PDF, TXT, DOCX, MD</li>
                                    <li>Processamento RAG avançado</li>
                                    <li>Categorização automática</li>
                                    <li>Indexação vetorial inteligente</li>
                                </ul>
                            </div>
                        </div>
                        <hr>
                        <div class="row">
                            <div class="col-md-6">
                                <h6><i class="bi bi-globe text-info me-1"></i>Sistema Web</h6>
                                <ul class="small">
                                    <li>Use via Claude Desktop</li>
                                    <li>Comandos: "consulte a dra_juliana sobre..."</li>
                                    <li>Criação interativa de perfis</li>
                                    <li>Upload direto de materiais</li>
                                </ul>
                            </div>
                            <div class="col-md-6">
                                <h6><i class="bi bi-database-fill text-warning me-1"></i>Banco Vetorial</h6>
                                <ul class="small">
                                    <li>ChromaDB para cada examinador</li>
                                    <li>Busca semântica avançada</li>
                                    <li>Embeddings contextuais</li>
                                    <li>Priorização por relevância</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fechar</button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    return document.getElementById('helpModal');
}

// Utility functions
function showAlert(type, title, message) {
    const alertClass = type === 'success' ? 'alert-success' : 
                      type === 'error' ? 'alert-danger' : 
                      type === 'warning' ? 'alert-warning' : 'alert-info';
    
    const iconClass = type === 'success' ? 'check-circle-fill' : 
                     type === 'error' ? 'exclamation-triangle-fill' : 
                     type === 'warning' ? 'exclamation-circle-fill' : 'info-circle-fill';
    
    const alertHtml = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            <i class="bi bi-${iconClass} me-2"></i>
            <strong>${title}</strong> ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertAdjacentHTML('afterbegin', alertHtml);
        
        // Auto-hide after 5 seconds
        setTimeout(() => {
            const alert = container.querySelector('.alert');
            if (alert) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        }, 5000);
    }
}

function showLoading(message = 'Carregando...') {
    const loadingHtml = `
        <div id="loadingOverlay" class="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center" 
             style="background-color: rgba(0,0,0,0.5); z-index: 9999;">
            <div class="card">
                <div class="card-body text-center">
                    <div class="spinner-border text-primary mb-3" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <p class="mb-0">${message}</p>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', loadingHtml);
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.remove();
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    switch(ext) {
        case 'pdf': return 'file-earmark-pdf-fill text-danger';
        case 'txt': case 'md': return 'file-earmark-text-fill text-primary';
        case 'docx': case 'doc': return 'file-earmark-word-fill text-info';
        default: return 'file-earmark-fill';
    }
}

// Form helpers
function validateExaminadorId(input) {
    let value = input.value;
    value = value.toLowerCase().replace(/[^a-z0-9_]/g, '');
    input.value = value;
    
    // Check if ID already exists
    if (value.length > 2) {
        checkExaminadorExists(value);
    }
}

function checkExaminadorExists(id) {
    fetch(`/api/examinador/exists/${id}`)
        .then(response => response.json())
        .then(data => {
            const input = document.getElementById('examinador_id');
            const feedback = input.nextElementSibling;
            
            if (data.exists) {
                input.classList.add('is-invalid');
                input.classList.remove('is-valid');
                if (feedback) {
                    feedback.textContent = 'Este ID já existe. Escolha outro.';
                }
            } else {
                input.classList.add('is-valid');
                input.classList.remove('is-invalid');
                if (feedback) {
                    feedback.textContent = 'ID disponível.';
                }
            }
        })
        .catch(error => {
            console.error('Error checking examiner ID:', error);
        });
}

function suggestIdFromName(nameInput) {
    const nome = nameInput.value;
    const idField = document.getElementById('examinador_id');
    
    if (!idField.value && nome) {
        const suggestedId = nome.toLowerCase()
            .replace(/prof\.?\s*/gi, 'prof_')
            .replace(/dr\.?\s*/gi, 'dr_')
            .replace(/dra\.?\s*/gi, 'dra_')
            .replace(/\s+/g, '_')
            .replace(/[^a-z0-9_]/g, '');
        idField.value = suggestedId;
        
        if (suggestedId.length > 2) {
            checkExaminadorExists(suggestedId);
        }
    }
}

// Export functions to global scope
window.verificarSistema = verificarSistema;
window.atualizarBancos = atualizarBancos;
window.mostrarAjuda = mostrarAjuda;
window.showAlert = showAlert;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.validateExaminadorId = validateExaminadorId;
window.suggestIdFromName = suggestIdFromName;
