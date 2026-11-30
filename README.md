# SAECQ — Sistema de Automação e Emissão de Certificados de Qualidade (Schulz S.A.)

Este repositório contém o desenvolvimento completo do sistema de gestão metrológica, validação de medições e emissão automatizada de certificados de calibração, desenvolvido para atender às demandas da empresa parceira da **UNISENAI — Schulz S.A.**.

**Instituição:** UniSENAI — Análise e Desenvolvimento de Sistemas  
**Unidade Curricular:** Projeto Aplicado I  
**Professor:** Prof. MSc. Hugo Menezes Barra  
**Empresa Parceira:** Schulz S.A. (Laboratório de Metrologia Dimensional)  

---

## 🚀 Tecnologias Utilizadas

- **Linguagem:** Python 3.x
- **Interface Gráfica (GUI):** Tkinter
- **Extração de Dados (ETL):** openpyxl (`.xlsx` / `.xlsm`)
- **Geração de Certificados:** fpdf2 (`.pdf`)
- **Banco de Dados:** SQLite 3
- **Empacotamento:** PyInstaller (`.exe`)
- **Controle de Versão:** Git & GitHub

---

## 📁 Estrutura do Projeto

```text
Projeto_Aplicado_1/
├── projeto_schulz_entrega2/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── equipamento.py         # Classe de domínio Equipamento
│   │   ├── medicao.py             # Regras de negócio e tolerância metrológica
│   │   └── tecnico.py             # Classe de domínio Técnico
│   ├── Certificados_Emitidos/     # Certificados PDF gerados nos testes (00091/2026 e 00092/2026)
│   ├── 01_estrutura.md            # Documentação da arquitetura inicial (AV 01)
│   ├── 02_dicionario.md           # Dicionário de dados (AV 02)
│   ├── 03_banco.sql               # Script SQL de criação das tabelas (AV 02)
│   ├── 06_mvp_parte1.md           # Especificação funcional do MVP Parte 1 (AV 03)
│   ├── 07_gerador_certificado.py  # Aplicação principal (ETL + GUI Tkinter + Gerador PDF)
│   ├── 08_mvp_final_manual.md     # Manual técnico e operacional do MVP Final (AV 04)
│   ├── banco.sqlite               # Arquivo do banco de dados relacional local
│   ├── build_script.bat           # Script de build para gerar o executável Windows (.exe)
│   ├── database.py                # Módulo de conexão, CRUD e consultas INNER JOIN
│   ├── main.py                    # Ponto de entrada de validação das classes POO
│   └── teste_*.py                 # Suíte de testes unitários e de integração
├── .gitignore                     # Configuração de arquivos ignorados pelo Git
└── README.md                      # Documentação principal
```

---

## 🛠️ Como Executar o Projeto

### 1. Clonar o repositório
```bash
git clone [https://github.com/ProjetoAplicado1/projeto-schulz-entrega02.git](https://github.com/ProjetoAplicado1/projeto-schulz-entrega02.git)
cd projeto-schulz-entrega02
```

### 2. Instalar as bibliotecas necessárias
```bash
pip install openpyxl fpdf2 pyinstaller
```

### 3. Executar a aplicação principal (Interface Gráfica + ETL + PDF)
```bash
cd projeto_schulz_entrega2
python 07_gerador_certificado.py
```

### 4. Gerar o executável Windows (`Schulz_Calibracao.exe`)
```bash
.\build_script.bat
```
O executável será gerado dentro da pasta `dist\Schulz_Calibracao.exe`.

---

## 📌 Histórico de Versões (AV 01 a AV 04)

- **`v2.0.0` (AV 04 - Entrega Final):** Aplicação completa com interface gráfica Tkinter (`07_gerador_certificado.py`), leitura automatizada de planilhas Excel (ETL), emissão de certificados oficiais em PDF (`fpdf2`), build do executável `.exe` (`build_script.bat`) e manual consolidado (`08_mvp_final_manual.md`).
- **`v1.0.2` (AV 03):** Consolidação do MVP Parte 1 com regras metrológicas, suíte de testes completa (`teste_*.py`) e documentação técnica (`06_mvp_parte1.md`).
- **`v1.0.1`:** Ajustes de validação de tolerância e integração com o módulo `database.py`.
- **`v1.0.0`:** Implementação das classes de domínio POO (`Equipamento`, `Tecnico`, `Medicao`) e persistência no SQLite 3.
- **`v0.3.0` (AV 02):** Script DDL de criação das tabelas (`03_banco.sql`) e integridade referencial.
- **`v0.2.0` (AV 02):** Dicionário de dados (`02_dicionario.md`) e modelagem relacional (3FN).
- **`v0.1.0` (AV 01):** Levantamento inicial de requisitos e estrutura do projeto (`01_estrutura.md`).

---

## 👥 Equipe: Grupo 12

- André Rodrigo Miranda
- Fabiana de Oliveira Gomes
- Tatiana Marques Domingos