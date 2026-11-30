import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import openpyxl
from fpdf import FPDF

import database
from models.tecnico import Tecnico
from models.equipamento import Equipamento
from models.medicao import Medicao


# ==================================================================================
# BLOCO 1: FUNÇÕES DE HIGIENIZAÇÃO E SANEAMENTO (de acordo com as regras da Entrga1)
# ==================================================================================

def limpar_texto(valor, padrao="NÃO INFORMADO"):
    """Remove espaços extras e trata valores vazios ou nulos."""
    if valor is None:
        return padrao
    texto = str(valor).strip()
    if texto == "" or texto.lower() in ("none", "nan", "nat"):
        return padrao
    return re.sub(r"\s+", " ", texto)      # Remove múltiplos espaços internos


def padronizar_tag_codigo(valor):
    """Limpa sufixos de teste (ex: '703.1208_TESTE' -> '703.1208') e padroniza em maiúsculo."""
    texto = limpar_texto(valor, "SEM-TAG").upper()
    texto = re.sub(r"_TESTE$", "", texto)
    texto = re.sub(r"[^A-Z0-9.\-/]", "", texto)     # Remove caracteres especiais inválidos mantendo letras, números, ponto, hífen e barra
    return texto if texto else "SEM-TAG"


def gerar_matricula_padrao(nome_tecnico):
    """Gera uma matrícula padronizada e única a partir do nome tratado do técnico."""
    sem_acento = unicodedata.normalize("NFKD", nome_tecnico).encode("ASCII", "ignore").decode("ASCII")
    limpo = re.sub(r"[^A-Z0-9]", "", sem_acento.upper())
    return f"TEC-{limpo[:10]}" if limpo else "TEC-PADRAO"


def converter_float(valor, padrao=0.0):
    """Converte números da planilha (mesmo com vírgula ou espaços) para float seguro."""
    if valor is None:
        return padrao
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().replace(",", ".")
    texto = re.sub(r"[^\d.\-+eE]", "", texto)      # Remove unidades de medida como 'mm' ou '°' se houver
    try:
        return float(texto)
    except ValueError:
        return padrao


def formatar_data(valor):
    """Padroniza datas do Excel (datetime ou string) para YYYY-MM-DD."""
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d")
    texto = limpar_texto(valor, "")
    if not texto:
        return datetime.now().strftime("%Y-%m-%d")
    return texto[:10]


# ==============================================================================
# BLOCO 2: EXTRAÇÃO E TRANSFORMAÇÃO DAS PLANILHAS DA SCHULZ S.A. (ETL)
# ==============================================================================

def processar_planilha_schulz(caminho_arquivo):
    """
    Lê a planilha Excel da Schulz S.A., aplica saneamento e grava no SQLite.
    Suporta tanto a planilha completa de calibração (abas 'Registro' e 'Importação')
    quanto o relatório bruto da máquina MMC (aba 'Report').
    """
    wb = openpyxl.load_workbook(caminho_arquivo, data_only=True)
    abas = wb.sheetnames

    dados_cabecalho = {}
    itens_medidos = []

    if "Importação" in abas:         # bloco para tratar a 'Planilha do Software com a Calibração do Dispositivo' (Abas 'Registro' e 'Importação')
        ws_imp = wb["Importação"]
        ws_reg = wb["Registro"] if "Registro" in abas else None
        ws_cert = wb["Certificado"] if "Certificado" in abas else None

        data_cal = formatar_data(ws_reg["C5"].value if ws_reg else None)                                   # 
        cliente = limpar_texto(ws_reg["C7"].value if ws_reg else None, "USINAGEM I").upper()               #
        tecnico_nome = limpar_texto(ws_reg["C9"].value if ws_reg else None, "TÉCNICO METROLOGIA").title()  # Extração dos metadados da aba Registro
        tag_codigo = padronizar_tag_codigo(ws_reg["C18"].value if ws_reg else "703.1208")                  #
        descricao_eq = limpar_texto(ws_reg["C20"].value if ws_reg else None, "Dispositivo de controle")    #

        num_cert_raw = ws_cert["F6"].value if ws_cert else None       # Número do certificado (ex: 00091/2026)
        num_certificado = limpar_texto(num_cert_raw, f"CERT-{datetime.now().strftime('%Y%m%d-%H%M%S')}")    # ou geração automática baseada no timestamp

        dados_cabecalho = {
            "data_calibracao": data_cal,
            "setor_cliente": cliente,
            "tecnico_nome": tecnico_nome,
            "turno": "Comercial / Metrologia",
            "tag_codigo": tag_codigo,
            "descricao_equipamento": descricao_eq,
            "numero_certificado": num_certificado,
        }

        linha_inicio = 7             # Lê as medições de 'DIMENSION' na aba Importação
        for row_idx in range(1, 15):
            val = str(ws_imp.cell(row=row_idx, column=2).value or "").strip().upper()
            if val == "DIMENSION":
                linha_inicio = row_idx + 1
                break

        for row in ws_imp.iter_rows(min_row=linha_inicio, values_only=True):
            if len(row) < 7:
                continue
            dimensao = limpar_texto(row[1], "")
            if not dimensao or row[5] is None:
                continue

            nominal = converter_float(row[2], 0.0)
            tol_pos = converter_float(row[3], 0.0)
            tol_neg = converter_float(row[4], 0.0)
            meas_1 = converter_float(row[5], 0.0)
            meas_2 = converter_float(row[6], meas_1)

            itens_medidos.append({
                "parametro_cota": dimensao.upper(),
                "valor_nominal": nominal,
                "tolerancia_pos": tol_pos,
                "tolerancia_neg": tol_neg,
                "meas_1": meas_1,
                "meas_2": meas_2,
            })

    elif "Report" in abas:        # bloco para tratar o 'Relatório Bruto da MMC' ('Registro MMC.xlsx' -> aba 'Report')
        ws_rep = wb["Report"]
        tag_codigo = padronizar_tag_codigo(ws_rep["B5"].value)
        data_cal = formatar_data(ws_rep["D5"].value)
        tecnico_nome = limpar_texto(ws_rep["B11"].value, "TÉCNICO MMC").title()
        fornecedor = limpar_texto(ws_rep["F11"].value, "USINAGEM / EXTERNO").upper()
        num_certificado = f"MMC-{tag_codigo}-{datetime.now().strftime('%Y%m%d%H%M')}"

        dados_cabecalho = {
            "data_calibracao": data_cal,
            "setor_cliente": fornecedor,
            "tecnico_nome": tecnico_nome,
            "turno": "Turno 1 - MMC",
            "tag_codigo": tag_codigo,
            "descricao_equipamento": "Dispositivo de Controle (Relatório MMC)",
            "numero_certificado": num_certificado,
        }

        for row in ws_rep.iter_rows(min_row=14, values_only=True):
            if len(row) < 5:
                continue
            dimensao = limpar_texto(row[0], "")
            if not dimensao or row[1] is None:
                continue

            actual = converter_float(row[1], 0.0)
            nominal = converter_float(row[2], 0.0)
            tol_pos = converter_float(row[3], 0.0)
            tol_neg = converter_float(row[4], 0.0)

            itens_medidos.append({
                "parametro_cota": dimensao.upper(),
                "valor_nominal": nominal,
                "tolerancia_pos": tol_pos,
                "tolerancia_neg": tol_neg,
                "meas_1": actual,
                "meas_2": actual,
            })
    else:
        raise ValueError(
            "Planilha não reconhecida. Selecione planilha contendo a aba 'Importação' ou 'Report'."
        )

    if not itens_medidos:
        raise ValueError("Nenhuma medição válida foi encontrada na planilha selecionada.")

    database.criar_tabelas()      # Persistência no Banco de Dados SQLite (Carga / Load)

    matricula_tec = gerar_matricula_padrao(dados_cabecalho["tecnico_nome"])
    tecnico_obj = Tecnico(
        matricula=matricula_tec,
        nome=dados_cabecalho["tecnico_nome"],
        turno=dados_cabecalho["turno"],
    )
    id_tecnico = database.obter_ou_criar_tecnico(tecnico_obj)

    equipamento_obj = Equipamento(
        tag_codigo=dados_cabecalho["tag_codigo"],
        descricao=dados_cabecalho["descricao_equipamento"],
        setor_cliente=dados_cabecalho["setor_cliente"],
    )
    id_equipamento = database.obter_ou_criar_equipamento(equipamento_obj)

    conexao = database.conectar()       # Este bloco evita duplicidade, caso o mesmo certificado seja reimportado
    cursor = conexao.cursor()
    cursor.execute("DELETE FROM medicao WHERE numero_certificado = ?", (dados_cabecalho["numero_certificado"],))
    conexao.commit()
    conexao.close()

    total_aprovados = 0
    total_reprovados = 0

    for item in itens_medidos:
        medicao_obj = Medicao(
            id_equipamento_fk=id_equipamento,
            id_tecnico_fk=id_tecnico,
            numero_certificado=dados_cabecalho["numero_certificado"],
            data_calibracao=dados_cabecalho["data_calibracao"],
            parametro_cota=item["parametro_cota"],
            valor_nominal=item["valor_nominal"],
            tolerancia_pos=item["tolerancia_pos"],
            tolerancia_neg=item["tolerancia_neg"],
            meas_1=item["meas_1"],
            meas_2=item["meas_2"],
        )
        database.inserir_medicao(medicao_obj)

        if medicao_obj.status_resultado == "APROVADO":
            total_aprovados += 1
        else:
            total_reprovados += 1

    dados_cabecalho["total_cotas"] = len(itens_medidos)
    dados_cabecalho["aprovados"] = total_aprovados
    dados_cabecalho["reprovados"] = total_reprovados
    dados_cabecalho["status_geral"] = "APROVADO" if total_reprovados == 0 else "REPROVADO"

    return dados_cabecalho


# ==============================================================================
# BLOCO 3: MOTOR DE EMISSÃO DE CERTIFICADO DE CALIBRAÇÃO EM PDF (JOIN SQLITE)
# ==============================================================================

class CertificadoPDF(FPDF):
    def header(self):         # Cabeçalho Institucional Schulz S.A. / SAECQ
        self.set_fill_color(15, 44, 89)  # Azul corporativo escuro
        self.rect(10, 10, 190, 22, "F")

        self.set_font("Helvetica", "B", 14)
        self.set_text_color(255, 255, 255)
        self.set_xy(14, 13)
        self.cell(0, 7, "SCHULZ S.A. - LABORATÓRIO DE METROLOGIA DIMENSIONAL", ln=True)

        self.set_font("Helvetica", "", 9)
        self.set_xy(14, 21)
        self.cell(0, 6, "SAECQ - Sistema de Automação e Emissão de Certificados de Qualidade", ln=True)
        self.ln(8)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        emissao = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        self.cell(0, 10, f"Documento gerado eletronicamente pelo SAECQ em {emissao} | Página {self.page_no()}", align="C")


def gerar_pdf_certificado(numero_certificado, pasta_saida=None):
    """Consulta o banco SQLite via INNER JOIN e gera o Certificado de Calibração em PDF."""
    registros = database.listar_medicoes_por_certificado(numero_certificado)
    if not registros:
        raise ValueError(f"Nenhum registro encontrado no banco para o certificado '{numero_certificado}'.")

    primeiro = registros[0]           # Desempacota dados do primeiro registro retornado pelo JOIN
    num_cert = primeiro[0]
    data_cal = primeiro[1]
    tag_codigo = primeiro[2]
    equipamento = primeiro[3]
    setor_cliente = primeiro[4]
    matricula_tec = primeiro[5]
    tecnico_nome = primeiro[6]

    reprovados = sum(1 for r in registros if r[15] == "REPROVADO")
    status_geral = "APROVADO" if reprovados == 0 else "REPROVADO"

    pdf = CertificadoPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_text_color(20, 20, 20)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(130, 8, f"CERTIFICADO DE CALIBRAÇÃO Nº {num_cert}")

    if status_geral == "APROVADO":          # Selo de Status 
        pdf.set_fill_color(22, 130, 65)
    else:
        pdf.set_fill_color(190, 35, 35)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(60, 8, f"STATUS: {status_geral}", border=0, ln=True, align="C", fill=True)
    pdf.ln(4)

    pdf.set_text_color(20, 20, 20)
    pdf.set_fill_color(240, 244, 248)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(190, 7, " 1. IDENTIFICAÇÃO DO INSTRUMENTO E EXECUÇÃO", border=1, ln=True, fill=True)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(95, 7, f" Código / TAG: {tag_codigo}", border=1)
    pdf.cell(95, 7, f" Data da Calibração: {data_cal}", border=1, ln=True)
    pdf.cell(95, 7, f" Denominação: {equipamento}", border=1)
    pdf.cell(95, 7, f" Setor / Solicitante: {setor_cliente}", border=1, ln=True)
    pdf.cell(190, 7, f" Técnico Executante: {tecnico_nome} ({matricula_tec})", border=1, ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)       # Tabela de Resultados Metrológicos
    pdf.cell(190, 7, " 2. RESULTADOS DAS MEDIÇÕES DIMENSIONAIS (mm)", border=1, ln=True, fill=True)

    pdf.set_font("Helvetica", "B", 8)      # Cabeçalho da Tabela
    pdf.set_fill_color(220, 228, 238)
    col_widths = [48, 20, 18, 18, 22, 22, 20, 22]
    headers = ["Cota / Parâmetro", "Nominal", "+Tol", "-Tol", "Med. 1", "Média Obt.", "Erro", "Resultado"]

    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)        # Linhas de Medição
    for r in registros:
        cota = str(r[7])[:26]
        nominal = f"{r[8]:.3f}"
        tol_p = f"+{abs(r[9]):.3f}"
        tol_n = f"{-abs(r[10]):.3f}"
        m1 = f"{r[11]:.4f}"
        media = f"{r[13]:.4f}"
        erro = f"{r[14]:+.4f}"
        status = r[15]

        pdf.set_text_color(20, 20, 20)
        pdf.cell(col_widths[0], 6.5, f" {cota}", border=1)
        pdf.cell(col_widths[1], 6.5, nominal, border=1, align="R")
        pdf.cell(col_widths[2], 6.5, tol_p, border=1, align="R")
        pdf.cell(col_widths[3], 6.5, tol_n, border=1, align="R")
        pdf.cell(col_widths[4], 6.5, m1, border=1, align="R")
        pdf.cell(col_widths[5], 6.5, media, border=1, align="R")
        pdf.cell(col_widths[6], 6.5, erro, border=1, align="R")

        if status == "APROVADO":
            pdf.set_text_color(22, 130, 65)
        else:
            pdf.set_text_color(190, 35, 35)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(col_widths[7], 6.5, status, border=1, align="C", ln=True)
        pdf.set_font("Helvetica", "", 8)

    pdf.ln(6)
    pdf.set_text_color(20, 20, 20)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(
        190,
        7,
        f" Resumo Final: {len(registros)} cotas avaliadas | {len(registros) - reprovados} Aprovadas | {reprovados} Reprovadas",
        border=1,
        ln=True,
    )

    if pasta_saida is None:
        pasta_saida = database.PASTA_PROJETO / "Certificados_Emitidos"
    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)

    nome_arquivo_seguro = re.sub(r"[^A-Za-z0-9._-]", "_", f"Certificado_{num_cert}_{tag_codigo}.pdf")
    caminho_pdf = pasta_saida / nome_arquivo_seguro
    pdf.output(str(caminho_pdf))
    return caminho_pdf


# ==========================================================
# BLOCO 4: INTERFACE GRÁFICA DE OPERAÇÃO (TKINTER)
# =========================================================

class AplicacaoSAECQ:
    def __init__(self, root):
        self.root = root
        self.root.title("SAECQ - Schulz S.A. | Gerador de Certificados de Calibração")
        self.root.geometry("860x580")
        self.root.configure(bg="#F4F6F9")

        self.ultimo_certificado = None
        self.ultimo_pdf = None

        database.criar_tabelas()
        self._construir_interface()
        self._atualizar_tabela()

    def _construir_interface(self):            # Barra Superior
        topo = tk.Frame(self.root, bg="#0F2C59", height=68)
        topo.pack(fill="x")
        tk.Label(
            topo,
            text="SCHULZ S.A. — SAECQ Metrologia",
            font=("Segoe UI", 15, "bold"),
            fg="white",
            bg="#0F2C59",
        ).pack(anchor="w", padx=20, pady=(10, 0))
        tk.Label(
            topo,
            text="Importação Automatizada de Planilhas, Validação Metrológica e Emissão de Certificados",
            font=("Segoe UI", 9),
            fg="#CBD5E1",
            bg="#0F2C59",
        ).pack(anchor="w", padx=20, pady=(0, 10))

        painel_acoes = tk.Frame(self.root, bg="#F4F6F9", pady=12)
        painel_acoes.pack(fill="x", padx=20)

        btn_importar = tk.Button(
            painel_acoes,
            text="1. Importar Planilha Schulz (.xlsx / .xlsm)",
            font=("Segoe UI", 10, "bold"),
            bg="#1D4ED8",
            fg="white",
            padx=14,
            pady=8,
            relief="flat",
            cursor="hand2",
            command=self.acao_importar_planilha,
        )
        btn_importar.pack(side="left", padx=(0, 10))

        self.btn_pdf = tk.Button(
            painel_acoes,
            text="2. Gerar Certificado PDF",
            font=("Segoe UI", 10, "bold"),
            bg="#CBD5E1",
            fg="white",
            disabledforeground="#475569",
            padx=14,
            pady=8,
            relief="flat",
            cursor="hand2",
            state="disabled",
            command=self.acao_gerar_pdf,
        )
        self.btn_pdf.pack(side="left", padx=(0, 10))

        btn_atualizar = tk.Button(
            painel_acoes,
            text="Atualizar Consulta SQLite",
            font=("Segoe UI", 9),
            bg="#E2E8F0",
            fg="#1E293B",
            padx=10,
            pady=8,
            relief="flat",
            cursor="hand2",
            command=self._atualizar_tabela,
        )
        btn_atualizar.pack(side="right")

        self.frame_status = tk.LabelFrame(       # Card de Resultado da Última Calibração
            self.root,
            text=" Resultado Consolidado da Calibração ",
            font=("Segoe UI", 9, "bold"),
            bg="white",
            fg="#0F2C59",
            padx=12,
            pady=10,
        )
        self.frame_status.pack(fill="x", padx=20, pady=(0, 10))

        self.lbl_resumo = tk.Label(
            self.frame_status,
            text="Nenhuma planilha importada nesta sessão. Clique em '1. Importar Planilha Schulz' para iniciar.",
            font=("Segoe UI", 10),
            bg="white",
            fg="#334155",
            justify="left",
        )
        self.lbl_resumo.pack(anchor="w")

        frame_tabela = tk.LabelFrame(
            self.root,
            text=" Registros Validados no Banco SQLite (Consulta Relacional INNER JOIN) ",
            font=("Segoe UI", 9, "bold"),
            bg="white",
            fg="#0F2C59",
            padx=10,
            pady=10,
        )
        frame_tabela.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        colunas = ("id", "tag", "tecnico", "cota", "nominal", "media", "erro", "status")
        self.tree = ttk.Treeview(frame_tabela, columns=colunas, show="headings", height=12)

        cabecalhos = [
            ("id", "ID", 45),
            ("tag", "Equipamento", 95),
            ("tecnico", "Técnico", 145),
            ("cota", "Parâmetro / Cota", 160),
            ("nominal", "Nominal", 75),
            ("media", "Média Obt.", 80),
            ("erro", "Erro", 75),
            ("status", "Status", 95),
        ]
        for col, titulo, largura in cabecalhos:
            self.tree.heading(col, text=titulo)
            self.tree.column(col, width=largura, anchor="center" if col in ("id", "tag", "status") else "e")

        self.tree.column("tecnico", anchor="w")
        self.tree.column("cota", anchor="w")

        scrollbar = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def acao_importar_planilha(self):
        caminho = filedialog.askopenfilename(
            title="Selecione a Planilha de Calibração da Schulz S.A.",
            filetypes=[("Planilhas Excel", "*.xlsx *.xlsm")],
        )
        if not caminho:
            return

        try:
            resumo = processar_planilha_schulz(caminho)
            self.ultimo_certificado = resumo["numero_certificado"]
            self.btn_pdf.config(state="normal", bg="#15803D", fg="white")

            cor_status = "#15803D" if resumo["status_geral"] == "APROVADO" else "#B91C1C"
            texto_resumo = (
                f"Certificado: {resumo['numero_certificado']}   |   "
                f"Equipamento: {resumo['tag_codigo']} ({resumo['descricao_equipamento']})\n"
                f"Técnico: {resumo['tecnico_nome']}   |   "
                f"Data: {resumo['data_calibracao']}   |   "
                f"Cotas: {resumo['total_cotas']} ({resumo['aprovados']} Aprovadas / {resumo['reprovados']} Reprovadas)\n"
                f"VEREDITO FINAL DA CALIBRAÇÃO: {resumo['status_geral']}"
            )
            self.lbl_resumo.config(text=texto_resumo, fg=cor_status, font=("Segoe UI", 10, "bold"))
            self._atualizar_tabela()

            messagebox.showinfo(
                "Importação Concluída",
                f"Planilha higienizada e gravada no SQLite com sucesso!\n\n"
                f"Status Geral: {resumo['status_geral']}\n"
                f"Aprovadas: {resumo['aprovados']} | Reprovadas: {resumo['reprovados']}",
            )
        except Exception as erro:
            messagebox.showerror("Erro na Importação", f"Não foi possível processar a planilha:\n\n{erro}")

    def acao_gerar_pdf(self):
        if not self.ultimo_certificado:
            messagebox.showwarning("Atenção", "Importe uma planilha primeiro.")
            return

        try:
            caminho_pdf = gerar_pdf_certificado(self.ultimo_certificado)
            self.ultimo_pdf = caminho_pdf
            messagebox.showinfo(
                "Certificado Emitido",
                f"Certificado de Calibração gerado com sucesso!\n\nSalvo em:\n{caminho_pdf}",
            )
        except Exception as erro:
            messagebox.showerror("Erro ao Gerar PDF", f"Falha na emissão do certificado:\n\n{erro}")

    def _atualizar_tabela(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        registros = database.listar_medicoes_com_join()
        for r in registros:          # r = (id_medicao, tag_codigo, equipamento, tecnico, parametro_cota, valor_nominal, valor_obtidomean, erro_calculado, status_resultado)
            self.tree.insert(
                "",
                "end",
                values=(
                    r[0],
                    r[1],
                    r[3],
                    r[4],
                    f"{r[5]:.3f}",
                    f"{r[6]:.4f}",
                    f"{r[7]:+.4f}",
                    r[8],
                ),
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacaoSAECQ(root)
    root.mainloop()