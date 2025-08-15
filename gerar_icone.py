#!/usr/bin/env python3
"""
Gerador de ícone para a Desktop Extension Banca Examinadora Virtual
Cria um ícone profissional representando uma banca examinadora com elementos jurídicos
"""

from PIL import Image, ImageDraw, ImageFont
import os

def criar_icone_banca_examinadora():
    """Cria um ícone profissional para a Banca Examinadora Virtual"""
    
    # Configurações do ícone
    tamanho = 512  # Tamanho base para alta qualidade
    cor_fundo = "#1a365d"  # Azul escuro profissional
    cor_principal = "#ffffff"  # Branco
    cor_secundaria = "#ffd700"  # Dourado para destaque
    cor_acento = "#4a90e2"  # Azul claro
    
    # Criar imagem base
    img = Image.new('RGBA', (tamanho, tamanho), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Fundo circular com gradiente simulado
    centro = tamanho // 2
    raio_externo = centro - 20
    
    # Círculo de fundo principal
    draw.ellipse([20, 20, tamanho-20, tamanho-20], 
                fill=cor_fundo, outline=cor_acento, width=8)
    
    # Elementos da banca examinadora
    
    # 1. Mesa/tribunal (retângulo na base)
    mesa_altura = 60
    mesa_largura = 320
    mesa_x = (tamanho - mesa_largura) // 2
    mesa_y = tamanho - mesa_altura - 80
    draw.rectangle([mesa_x, mesa_y, mesa_x + mesa_largura, mesa_y + mesa_altura],
                  fill=cor_secundaria, outline=cor_principal, width=3)
    
    # 2. Três figuras representando os examinadores
    figura_largura = 40
    figura_altura = 80
    espacamento = 80
    
    for i in range(3):
        x = centro - figura_largura//2 + (i-1) * espacamento
        y = mesa_y - figura_altura - 20
        
        # Corpo (retângulo)
        draw.rectangle([x, y + 30, x + figura_largura, y + figura_altura],
                      fill=cor_principal, outline=cor_acento, width=2)
        
        # Cabeça (círculo)
        raio_cabeca = 15
        centro_cabeca_x = x + figura_largura//2
        centro_cabeca_y = y + 15
        draw.ellipse([centro_cabeca_x - raio_cabeca, centro_cabeca_y - raio_cabeca,
                     centro_cabeca_x + raio_cabeca, centro_cabeca_y + raio_cabeca],
                    fill=cor_principal, outline=cor_acento, width=2)
    
    # 3. Livros/documentos (representando conhecimento jurídico)
    for i in range(4):
        livro_x = 60 + i * 15
        livro_y = 120 + i * 5
        livro_largura = 80
        livro_altura = 12
        
        cor_livro = cor_secundaria if i % 2 == 0 else cor_acento
        draw.rectangle([livro_x, livro_y, livro_x + livro_largura, livro_y + livro_altura],
                      fill=cor_livro, outline=cor_principal, width=1)
    
    # 4. Símbolo da justiça (balança simplificada)
    balanca_centro_x = centro + 120
    balanca_centro_y = 180
    
    # Haste central
    draw.line([balanca_centro_x, balanca_centro_y - 40, balanca_centro_x, balanca_centro_y + 20],
             fill=cor_secundaria, width=4)
    
    # Pratos da balança
    prato_raio = 25
    # Prato esquerdo
    draw.ellipse([balanca_centro_x - 60 - prato_raio, balanca_centro_y - prato_raio,
                 balanca_centro_x - 60 + prato_raio, balanca_centro_y + prato_raio],
                fill=cor_secundaria, outline=cor_principal, width=2)
    
    # Prato direito
    draw.ellipse([balanca_centro_x + 60 - prato_raio, balanca_centro_y - prato_raio,
                 balanca_centro_x + 60 + prato_raio, balanca_centro_y + prato_raio],
                fill=cor_secundaria, outline=cor_principal, width=2)
    
    # Correntes da balança
    draw.line([balanca_centro_x - 30, balanca_centro_y - 20, balanca_centro_x - 60, balanca_centro_y],
             fill=cor_secundaria, width=3)
    draw.line([balanca_centro_x + 30, balanca_centro_y - 20, balanca_centro_x + 60, balanca_centro_y],
             fill=cor_secundaria, width=3)
    
    # 5. Texto "BEV" (Banca Examinadora Virtual) - discreto
    try:
        # Tentar usar fonte do sistema
        font_size = 36
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
    except:
        # Fallback para fonte padrão
        font = ImageFont.load_default()
    
    texto = "BEV"
    bbox = draw.textbbox((0, 0), texto, font=font)
    texto_largura = bbox[2] - bbox[0]
    texto_altura = bbox[3] - bbox[1]
    
    texto_x = centro - texto_largura // 2
    texto_y = tamanho - 60
    
    # Sombra do texto
    draw.text((texto_x + 2, texto_y + 2), texto, fill="#000000", font=font)
    # Texto principal
    draw.text((texto_x, texto_y), texto, fill=cor_secundaria, font=font)
    
    # 6. Elementos decorativos (estrelas pequenas representando excelência)
    estrelas_pos = [(100, 100), (400, 120), (80, 350), (420, 380)]
    for x, y in estrelas_pos:
        # Estrela simples (losango)
        pontos = [(x, y-8), (x+6, y), (x, y+8), (x-6, y)]
        draw.polygon(pontos, fill=cor_secundaria, outline=cor_principal, width=1)
    
    return img

def salvar_icone_multiplos_tamanhos(img_base):
    """Salva o ícone em múltiplos tamanhos para compatibilidade"""
    tamanhos = [512, 256, 128, 64, 32, 16]
    
    for tamanho in tamanhos:
        img_redimensionada = img_base.resize((tamanho, tamanho), Image.Resampling.LANCZOS)
        nome_arquivo = f"icon_{tamanho}x{tamanho}.png"
        img_redimensionada.save(nome_arquivo, "PNG", optimize=True)
        print(f"✅ Ícone salvo: {nome_arquivo}")
    
    # Salvar como icon.png principal (256x256 para Desktop Extension)
    img_principal = img_base.resize((256, 256), Image.Resampling.LANCZOS)
    img_principal.save("icon.png", "PNG", optimize=True)
    print(f"✅ Ícone principal salvo: icon.png")

def criar_icone_dashboard():
    """Cria um ícone específico para o dashboard web"""
    
    # Configurações do ícone dashboard
    tamanho = 512
    cor_fundo = "#2d3748"  # Cinza escuro moderno
    cor_principal = "#ffffff"  # Branco
    cor_acento = "#4299e1"  # Azul dashboard
    cor_destaque = "#48bb78"  # Verde sucesso
    cor_secundaria = "#ed8936"  # Laranja dashboard
    
    # Criar imagem base
    img = Image.new('RGBA', (tamanho, tamanho), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Fundo com bordas arredondadas (simulando tela)
    margem = 40
    raio = 60
    
    # Fundo principal (tela do dashboard)
    draw.rounded_rectangle([margem, margem, tamanho-margem, tamanho-margem],
                          radius=raio, fill=cor_fundo, outline=cor_acento, width=6)
    
    # Barra superior (header do dashboard)
    header_altura = 80
    draw.rounded_rectangle([margem+10, margem+10, tamanho-margem-10, margem+header_altura],
                          radius=20, fill=cor_acento)
    
    # Título do dashboard (três pontos representando menu)
    for i in range(3):
        x = margem + 30 + i * 20
        y = margem + 35
        draw.ellipse([x, y, x+12, y+12], fill=cor_principal)
    
    # Ícone de dashboard no header (grid pequeno)
    grid_x = tamanho - margem - 60
    grid_y = margem + 25
    grid_size = 8
    spacing = 12
    
    for row in range(2):
        for col in range(2):
            x = grid_x + col * spacing
            y = grid_y + row * spacing
            draw.rectangle([x, y, x+grid_size, y+grid_size], fill=cor_principal)
    
    # Cards/widgets do dashboard (3x2 grid)
    card_largura = 120
    card_altura = 80
    card_spacing_x = 140
    card_spacing_y = 100
    start_x = margem + 50
    start_y = margem + header_altura + 40
    
    cores_cards = [cor_destaque, cor_secundaria, cor_acento, cor_destaque, cor_secundaria, cor_acento]
    
    for i in range(6):
        row = i // 3
        col = i % 3
        
        if row >= 2:  # Apenas 2 linhas
            break
            
        x = start_x + col * card_spacing_x
        y = start_y + row * card_spacing_y
        
        # Card background
        draw.rounded_rectangle([x, y, x+card_largura, y+card_altura],
                              radius=15, fill=cores_cards[i], outline=cor_principal, width=2)
        
        # Ícone no card
        icon_x = x + 20
        icon_y = y + 15
        
        if i == 0:  # Usuários/Examinadores
            # Três círculos representando pessoas
            for j in range(3):
                cx = icon_x + j * 15
                cy = icon_y + 10
                draw.ellipse([cx, cy, cx+10, cy+10], fill=cor_principal)
        elif i == 1:  # Documentos
            # Retângulos representando documentos
            for j in range(3):
                dx = icon_x + j * 8
                dy = icon_y + j * 5
                draw.rectangle([dx, dy, dx+25, dy+20], fill=cor_principal, outline=cor_fundo, width=1)
        elif i == 2:  # Estatísticas
            # Gráfico de barras
            alturas = [15, 25, 20, 30]
            for j, altura in enumerate(alturas):
                bx = icon_x + j * 8
                by = icon_y + 30 - altura
                draw.rectangle([bx, by, bx+6, icon_y+30], fill=cor_principal)
        elif i == 3:  # Configurações
            # Engrenagem simples
            center_x = icon_x + 15
            center_y = icon_y + 15
            draw.ellipse([center_x-12, center_y-12, center_x+12, center_y+12], 
                        fill=cor_principal, outline=cor_fundo, width=3)
            draw.ellipse([center_x-6, center_y-6, center_x+6, center_y+6], fill=cor_fundo)
        elif i == 4:  # Upload/Materiais
            # Seta para cima
            pontos = [(icon_x+15, icon_y+5), (icon_x+25, icon_y+15), (icon_x+20, icon_y+15),
                     (icon_x+20, icon_y+25), (icon_x+10, icon_y+25), (icon_x+10, icon_y+15), (icon_x+5, icon_y+15)]
            draw.polygon(pontos, fill=cor_principal)
        elif i == 5:  # Busca/Consultas
            # Lupa
            draw.ellipse([icon_x+5, icon_y+5, icon_x+20, icon_y+20], 
                        fill=None, outline=cor_principal, width=3)
            draw.line([icon_x+18, icon_y+18, icon_x+25, icon_y+25], fill=cor_principal, width=3)
        
        # Texto indicativo no card (linha simples)
        text_y = y + card_altura - 15
        draw.rectangle([x+10, text_y, x+card_largura-10, text_y+3], fill=cor_principal)
    
    # Indicador de atividade (ponto verde no canto)
    status_x = tamanho - margem - 30
    status_y = margem + 20
    draw.ellipse([status_x, status_y, status_x+16, status_y+16], fill=cor_destaque)
    draw.ellipse([status_x+3, status_y+3, status_x+13, status_y+13], fill=cor_principal)
    
    return img

def salvar_icone_dashboard(img_dashboard):
    """Salva o ícone do dashboard em múltiplos tamanhos"""
    tamanhos = [256, 128, 64, 32, 16]
    
    for tamanho in tamanhos:
        img_redimensionada = img_dashboard.resize((tamanho, tamanho), Image.Resampling.LANCZOS)
        nome_arquivo = f"dashboard_icon_{tamanho}x{tamanho}.png"
        img_redimensionada.save(nome_arquivo, "PNG", optimize=True)
        print(f"✅ Ícone dashboard salvo: {nome_arquivo}")
    
    # Salvar como dashboard_icon.png principal
    img_principal = img_dashboard.resize((64, 64), Image.Resampling.LANCZOS)
    img_principal.save("dashboard_icon.png", "PNG", optimize=True)
    print(f"✅ Ícone dashboard principal salvo: dashboard_icon.png")

def main():
    """Função principal"""
    print("🎨 Gerando ícones para Banca Examinadora Virtual...")
    
    # Verificar se PIL está disponível
    try:
        # Gerar ícone principal da extensão
        print("\n📦 Gerando ícone principal da extensão...")
        img_principal = criar_icone_banca_examinadora()
        salvar_icone_multiplos_tamanhos(img_principal)
        
        # Gerar ícone específico do dashboard
        print("\n🌐 Gerando ícone específico do dashboard...")
        img_dashboard = criar_icone_dashboard()
        salvar_icone_dashboard(img_dashboard)
        
        print("\n🎉 Ícones gerados com sucesso!")
        print("📁 Arquivos criados:")
        print("   📦 EXTENSÃO:")
        print("      - icon.png (principal para Desktop Extension)")
        print("      - icon_*x*.png (múltiplos tamanhos)")
        print("   🌐 DASHBOARD:")
        print("      - dashboard_icon.png (para interface web)")
        print("      - dashboard_icon_*x*.png (múltiplos tamanhos)")
        
        # Mostrar informações dos ícones
        print(f"\n📊 Informações dos ícones:")
        print(f"   📦 ÍCONE PRINCIPAL:")
        print(f"      - Tema: Banca Examinadora Virtual")
        print(f"      - Elementos: Mesa de tribunal, examinadores, balança, livros")
        print(f"      - Cores: Azul profissional, dourado, branco")
        print(f"   🌐 ÍCONE DASHBOARD:")
        print(f"      - Tema: Interface de gerenciamento")
        print(f"      - Elementos: Cards, widgets, estatísticas, controles")
        print(f"      - Cores: Cinza moderno, azul, verde, laranja")
        print(f"   📄 FORMATO: PNG com transparência")
        
    except ImportError:
        print("❌ Erro: PIL (Pillow) não está instalado")
        print("💡 Execute: pip install Pillow")
        return False
    except Exception as e:
        print(f"❌ Erro ao gerar ícones: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()
