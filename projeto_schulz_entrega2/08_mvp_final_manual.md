# Manual do Sistema — MVP Final (SAECQ - Schulz S.A.)
**Entrega:** AV 04 — Automação da Leitura de Planilhas, Banco de Dados, Tela e PDF  
**Sistema:** SAECQ (Sistema de Automação e Emissão de Certificados de Qualidade)  

---

## 1. O que o Sistema Faz na Prática

O **SAECQ** foi criado para automatizar a emissão de certificados de calibração da **Schulz S.A.**. Antes, os dados precisavam ser conferidos e digitados manualmente da planilha do software de medição para o certificado final, o que tomava tempo e aumentava o risco de erro de digitação.

Com o sistema pronto, todo o processo acontece em **4 passos automáticos**:
1. **Leitura da Planilha (`Excel`):** O sistema abre a planilha `.xlsx` ou `.xlsm`, lê os dados do cabeçalho (aba `Certificado`) e todas as medidas feitas no equipamento (aba `Importação`), limpando textos e convertendo números automaticamente.
2. **Conferência das Regras de Qualidade:** O código calcula a média das duas medições (`MEAS 1` e `MEAS 2`), verifica o erro em relação ao valor esperado e compara com a tolerância permitida para definir se cada item foi **`APROVADO`** ou **`REPROVADO`**.
3. **Gravação no Banco de Dados (`SQLite`):** Tudo fica salvo de forma organizada em um arquivo local (`banco.sqlite`), separando os dados do equipamento, do técnico e das medições, mas mantendo tudo ligado entre si para consultas futuras.
4. **Geração do Certificado (`PDF`):** Com um clique, o sistema busca os dados salvos no banco e monta automaticamente o certificado oficial em PDF dentro da pasta `Certificados_Emitidos/`.

---

## 2. Organização das Pastas e Arquivos

```text
projeto_schulz_entrega2/
├── models/                        # Regras de negócio e cálculos do sistema
│   ├── __init__.py
│   ├── equipamento.py             # Estrutura e validação dos dados do equipamento
│   ├── tecnico.py                 # Estrutura e validação dos dados do técnico
│   └── medicao.py                 # Cálculo da média, erro e status (Aprovado/Reprovado)
├── Certificados_Emitidos/         # Pasta criada automaticamente com os PDFs prontos
├── dist/
│   └── Schulz_Calibracao.exe      # Programa final para Windows (não precisa de Python)
├── 01_estrutura.md                # Levantamento inicial do problema (AV 01)
├── 02_dicionario.md               # Explicação de cada campo do banco (AV 02)
├── 03_banco.sql                   # Comandos SQL de criação das tabelas (AV 02)
├── 06_mvp_parte1.md               # Documentação da primeira parte do código (AV 03)
├── 07_gerador_certificado.py      # Arquivo principal (leitura do Excel + Tela + PDF)
├── 08_mvp_final_manual.md         # Este manual do sistema (AV 04)
├── banco.sqlite                   # Arquivo do banco de dados do sistema
├── build_script.bat               # Atalho para gerar o arquivo executável (.exe)
└── database.py                    # Arquivo que faz a comunicação com o banco SQLite
```

---

## 3. Como Usar o Programa (Guia para o Técnico / Usuário)

Esta parte explica como usar o programa pronto no Windows, sem precisar abrir código ou instalar o Python.

### Passo 1: Abrir o Programa
1. Abra a pasta **`dist/`** e dê um duplo clique no arquivo **`Schulz_Calibracao.exe`**.
2. Na primeira vez que você abrir, o programa cria sozinho o arquivo `banco.sqlite` na mesma pasta para guardar o histórico das calibrações.

### Passo 2: Importar a Planilha e Gerar o PDF
1. Clique no botão azul **"1. Importar Planilha Schulz (.xlsx / .xlsm)"** e escolha a planilha gerada pelo equipamento de medição.
2. **Confira o resultado na tela:**
   * Na parte de cima, aparecem os dados gerais (Número do Certificado, Data, Equipamento, Técnico e o **Status Final**, que fica **verde** se estiver `APROVADO` ou **vermelho** se estiver `REPROVADO`).
   * Na tabela de baixo, aparecem todas as medidas lidas e salvas no banco de dados.
3. **Gerar o Certificado:** Assim que a planilha é importada, o botão **"2. Gerar Certificado PDF"** fica verde e liberado. Clique nele.
4. O arquivo PDF será salvo automaticamente dentro da pasta **`Certificados_Emitidos/`** (exemplo: `Certificado_00091_2026.pdf`).

---

## 4. Como Rodar e Testar no VS Code (Guia para a Equipe)

Esta parte reúne todos os comandos do terminal para que qualquer integrante do grupo consiga rodar o código no próprio computador, fazer testes ou gerar uma nova versão do executável.

### 4.1. Instalar as Bibliotecas Necessárias
Abra o terminal do VS Code (`Ctrl + '`), entre na pasta do projeto e instale as 3 bibliotecas externas usadas no projeto:

```powershell
cd projeto_schulz_entrega2
pip install openpyxl fpdf2 pyinstaller
```

* **`openpyxl`**: permite que o Python leia planilhas do Excel.
* **`fpdf2`**: permite que o Python crie arquivos PDF do zero.
* **`pyinstaller`**: transforma o código Python em um programa `.exe` para Windows.

### 4.2. Rodar o Sistema pelo Código-Fonte
Para abrir a tela do sistema direto pelo VS Code:

```powershell
python 07_gerador_certificado.py
```

*Dica para testes:* Se você alterar a estrutura das tabelas do banco de dados e precisar zerar o banco antigo de testes, basta fechar a janela do programa, apagar o arquivo `banco.sqlite` e rodar `python 07_gerador_certificado.py` novamente. O sistema criará um banco limpo automaticamente.

### 4.3. Como Gerar o Executável (`Schulz_Calibracao.exe`)
Na pasta raiz do projeto existe o arquivo **`build_script.bat`**, que já tem o comando pronto para empacotar todo o sistema:

```bat
@echo off
echo ========================================================
echo   Gerando Executavel SAECQ - Schulz S.A. (.exe)
echo ========================================================
python -m PyInstaller --noconfirm --onefile --windowed --name "Schulz_Calibracao" 07_gerador_certificado.py
echo.
echo Build finalizado! O executavel esta na pasta dist\Schulz_Calibracao.exe
pause
```

**O que cada opção desse comando faz:**
* `--noconfirm`: substitui o executável antigo sem ficar pedindo confirmação no terminal.
* `--onefile`: junta o Python, as bibliotecas e nossos arquivos em um único arquivo `.exe`.
* `--windowed`: faz o programa abrir apenas com a janela visual, escondendo aquela tela preta do terminal atrás.
* `--name "Schulz_Calibracao"`: define o nome do arquivo final.

**Para gerar o `.exe` pelo terminal do VS Code, digite:**
```powershell
.\build_script.bat
```
Quando terminar, o executável estará dentro da pasta `dist/`. Você pode abrir essa pasta direto pelo terminal digitando:
```powershell
explorer dist
```

---

## 5. Testes Realizados para Validar o Sistema

Para comprovar que o sistema funciona tanto quando o equipamento passa na calibração quanto quando apresenta defeito, foram realizados **2 testes completos**:

| Cenário Testado | Planilha Utilizada | Nº Certificado | O que Aconteceu no Sistema | Arquivo PDF Gerado |
| :--- | :--- | :--- | :--- | :--- |
| **Teste 1: Reprovado** | `Planilha do Software com a Calibração do Dispositivo.xlsx` (Planilha original) | `00091/2026` | Algumas medidas de posição (`62P`, `13P`, `106P`) passaram do limite de `0.1 mm`. O sistema marcou esses itens e exibiu **`REPROVADO`** em vermelho na tela e no PDF. | `Certificados_Emitidos/Certificado_00091_2026.pdf` |
| **Teste 2: Aprovado** | `Planilha_Teste_Aprovado.xlsx` (Cópia com medidas ajustadas para `0.015 mm`) | `00092/2026` | Todas as 14 medidas ficaram dentro da tolerância permitida. O sistema exibiu **`APROVADO`** em verde e salvou como um novo certificado sem apagar o anterior. | `Certificados_Emitidos/Certificado_00092_2026.pdf` |

*(Lembrete para a equipe: anexar os prints das duas telas e dos dois PDFs gerados na entrega da AV 04 e nos slides da AV 05).*

---

## 6. Melhorias Feitas Durante os Testes Finais

Durante os testes da interface e do banco de dados, fizemos três ajustes importantes para deixar o sistema mais seguro e fácil de usar:
1. **Visual dos Botões na Tela:** Melhoramos o contraste do botão **"2. Gerar Certificado PDF"**. Enquanto nenhuma planilha foi importada, ele fica cinza claro com texto escuro (bloqueado); assim que a planilha é carregada, ele muda para verde com letra branca (liberado).
2. **Reimportação sem Duplicar Dados:** Se o técnico precisar corrigir uma planilha e importá-la novamente com o mesmo número de certificado, o sistema limpa os registros antigos daquele certificado antes de salvar os novos, evitando linhas repetidas no PDF.
3. **Atualização do Arquivo `banco.sqlite`:** Recriamos o arquivo do banco para garantir que ele aceite várias medidas diferentes ligadas ao mesmo número de certificado.