import os
import re
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk


CAMINHO_RAIZ_REDE = r"M:\001 - Vistorias de Campo"
EXTENSOES_FOTOS = (".jpg", ".jpeg", ".png", ".heic", ".webp")
ANOS_DISPONIVEIS = ("2024", "2025", "2026")
MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)
PADRAO_PERIODO = re.compile(r"^(\d{2}\.\d{2}\.\d{4}) a (\d{2}\.\d{2}\.\d{4})$")

vistorias = {
    "manual": "Manual",
    "mecânico": "Mecânico",
    "mecanico": "Mecânico",
    "mecânica": "Mecânico",
    "mecanica": "Mecânico",
}


def listar_rhs_disponiveis(caminho_base):
    if not os.path.exists(caminho_base):
        return {}

    rhs = []
    try:
        with os.scandir(caminho_base) as entradas:
            for entrada in entradas:
                if not entrada.is_dir():
                    continue
                match = re.fullmatch(
                    r"\d{2}\s*-\s*Vistorias de Campo\s+(RH .+)",
                    entrada.name,
                    re.IGNORECASE,
                )
                if match:
                    rhs.append((match.group(1).strip(), entrada.name))
    except OSError as erro:
        print(f"Erro ao listar RHs: {erro}")
    return dict(sorted(rhs, key=lambda item: item[1]))


def listar_periodos_disponiveis(caminho_rh, ano):
    periodos_por_nome = {}
    pastas = (Path(caminho_rh) / str(ano), Path(caminho_rh))

    for pasta in pastas:
        if not pasta.is_dir():
            continue
        with os.scandir(pasta) as entradas:
            for entrada in entradas:
                if not entrada.is_dir():
                    continue
                match = PADRAO_PERIODO.fullmatch(entrada.name)
                if not match:
                    continue

                try:
                    data_inicio = datetime.strptime(match.group(1), "%d.%m.%Y")
                except ValueError:
                    print(f"Período ignorado por data inicial inválida: {entrada.name}")
                    continue

                try:
                    data_fim = datetime.strptime(match.group(2), "%d.%m.%Y")
                except ValueError:
                    print(f"Data final inválida no período '{entrada.name}'; considerando a data inicial.")
                    data_fim = None

                if data_inicio.year != ano and (data_fim is None or data_fim.year != ano):
                    continue
                periodos_por_nome.setdefault(
                    entrada.name, (data_inicio, entrada.name, Path(entrada.path))
                )

    return sorted(periodos_por_nome.values(), key=lambda item: (item[0], item[1]))


def possui_divisao_vistoria(caminho_periodo):
    return any(
        entrada.is_dir() and vistorias.get(entrada.name.casefold()) in {"Manual", "Mecânico"}
        for entrada in Path(caminho_periodo).iterdir()
    )


def limpar_nome_exibicao(nome):
    nome = re.sub(r"(?i)\s*\(\s*manual\s*\)", "", nome)
    nome = re.sub(r"(?i)(?:^|[_-])\s*manual(?=$|[\s_-])", "", nome)
    nome = re.sub(r"(?i)(?:^|[\s_-])\s*finalizad[oa](?=$|[\s_-])", "", nome)
    nome = re.sub(r"\s+", " ", nome)
    return nome.strip(" _-")


def buscar_pasta_por_termos(caminho_corpo_hidrico, termos_aceitos):
    try:
        with os.scandir(caminho_corpo_hidrico) as sub_entradas:
            for item in sub_entradas:
                if item.is_dir():
                    nome_lower = item.name.lower()
                    if any(termo in nome_lower for termo in termos_aceitos):
                        return item.path
    except OSError:
        pass
    return None


def buscar_pasta_boletim(caminho_corpo_hidrico):
    return buscar_pasta_por_termos(
        caminho_corpo_hidrico,
        ["boletim", "boletins", "btv", "bvp"],
    )


def buscar_pasta_fotos(caminho_corpo_hidrico):
    return buscar_pasta_por_termos(
        caminho_corpo_hidrico,
        ["foto", "fotos", "fotografia", "fotografias"],
    )


def obter_caminho_alvo(caminho_periodo, rh_nome, tipo_vistoria):
    rh_iii_2024 = rh_nome == "RH III" and caminho_periodo.parent.name == "2024"
    periodo_sem_divisao = rh_iii_2024 and not possui_divisao_vistoria(caminho_periodo)
    caminho_alvo = caminho_periodo if periodo_sem_divisao else None
    tipo_normalizado = vistorias.get(tipo_vistoria.lower(), tipo_vistoria)

    if not periodo_sem_divisao:
        for subpasta in caminho_periodo.iterdir():
            if subpasta.is_dir() and vistorias.get(subpasta.name.lower()) == tipo_normalizado:
                caminho_alvo = subpasta
                break

    return caminho_alvo, periodo_sem_divisao, tipo_normalizado, rh_iii_2024


def listar_boletins_pdfs(caminho_periodo, rh_nome, tipo_vistoria, periodo):
    if not caminho_periodo.is_dir():
        return None, f"A pasta do período '{periodo}' não foi encontrada:\n{caminho_periodo}", periodo

    try:
        caminho_alvo, periodo_sem_divisao, tipo_normalizado, rh_iii_2024 = obter_caminho_alvo(
            caminho_periodo, rh_nome, tipo_vistoria
        )
    except OSError as erro:
        return None, f"Não foi possível verificar as pastas do período:\n{erro}", periodo

    if not caminho_alvo or not caminho_alvo.exists():
        return None, (
            f"Caminho da vistoria '{tipo_vistoria}' não existe em:\n{caminho_periodo}"
        ), periodo

    resultados = []
    try:
        with os.scandir(caminho_alvo) as entradas:
            for entrada in entradas:
                if not entrada.is_dir():
                    continue

                if periodo_sem_divisao:
                    eh_manual = "manual" in entrada.name.casefold()
                    if eh_manual != (tipo_normalizado == "Manual"):
                        continue

                nome_exibicao = limpar_nome_exibicao(entrada.name) if rh_iii_2024 else entrada.name
                partes = re.split(r"\s*-\s*", nome_exibicao, maxsplit=1)
                if len(partes) != 2 or not partes[0].strip() or not partes[1].strip():
                    continue

                municipio, corpo_hidrico = partes
                pasta_boletim = buscar_pasta_boletim(entrada.path)
                lista_pdfs = []

                if pasta_boletim and os.path.exists(pasta_boletim):
                    with os.scandir(pasta_boletim) as arquivos_boletim:
                        for item in arquivos_boletim:
                            if item.is_file() and item.name.lower().endswith(".pdf"):
                                lista_pdfs.append(item.name)
                lista_pdfs.sort()

                resultados.append({
                    "RH": rh_nome,
                    "Tipo de Vistoria": tipo_vistoria,
                    "Município": municipio.strip(),
                    "Corpo Hídrico": corpo_hidrico.strip(),
                    "Quantidade": len(lista_pdfs),
                    "Nomes dos Arquivos": " | ".join(lista_pdfs) if lista_pdfs else "Nenhum PDF na pasta Boletim",
                })
    except OSError as erro:
        return None, f"Não foi possível ler os boletins do período:\n{erro}", periodo

    return resultados, None, periodo


def mapear_fotos_por_data(pasta_fotos):
    resumo_datas = {}
    try:
        with os.scandir(pasta_fotos) as subpastas:
            for item in subpastas:
                if not item.is_dir():
                    continue
                qtd_fotos_dia = 0
                with os.scandir(item.path) as arquivos:
                    for arq in arquivos:
                        if arq.is_file() and arq.name.lower().endswith(EXTENSOES_FOTOS):
                            qtd_fotos_dia += 1
                resumo_datas[item.name.strip()] = qtd_fotos_dia
    except OSError as erro:
        print(f"Erro ao ler pasta de fotos: {erro}")
    return resumo_datas


def escanear_fotos_rede(caminho_periodo, rh_nome, tipo_vistoria, periodo):
    if not caminho_periodo.is_dir():
        return None, f"A pasta do período '{periodo}' não foi encontrada:\n{caminho_periodo}", periodo

    try:
        caminho_alvo, periodo_sem_divisao, tipo_normalizado, rh_iii_2024 = obter_caminho_alvo(
            caminho_periodo, rh_nome, tipo_vistoria
        )
    except OSError as erro:
        return None, f"Não foi possível verificar as pastas do período:\n{erro}", periodo

    if not caminho_alvo or not caminho_alvo.exists():
        return None, (
            f"Caminho da vistoria '{tipo_vistoria}' não existe em:\n{caminho_periodo}"
        ), periodo

    resultados = []
    try:
        with os.scandir(caminho_alvo) as entradas:
            for entrada in entradas:
                if not entrada.is_dir():
                    continue

                if periodo_sem_divisao:
                    eh_manual = "manual" in entrada.name.casefold()
                    if eh_manual != (tipo_normalizado == "Manual"):
                        continue

                nome_exibicao = limpar_nome_exibicao(entrada.name) if rh_iii_2024 else entrada.name
                partes = re.split(r"\s*-\s*", nome_exibicao, maxsplit=1)
                if len(partes) != 2 or not partes[0].strip() or not partes[1].strip():
                    continue

                municipio, corpo_hidrico = partes
                pasta_fotos = buscar_pasta_fotos(entrada.path)
                detalhe_datas = mapear_fotos_por_data(pasta_fotos) if pasta_fotos and os.path.exists(pasta_fotos) else {}

                resumo_str = (
                    " | ".join(f"{data} ({qtd} fotos)" for data, qtd in sorted(detalhe_datas.items()))
                    if detalhe_datas
                    else "Nenhuma pasta de data / foto encontrada"
                )

                resultados.append({
                    "RH": rh_nome,
                    "Tipo de Vistoria": tipo_vistoria,
                    "Município": municipio.strip(),
                    "Corpo Hídrico": corpo_hidrico.strip(),
                    "Quantidade": len(detalhe_datas),
                    "Detalhamento por Data": resumo_str,
                    "_dados_brutos": detalhe_datas,
                })
    except OSError as erro:
        return None, f"Não foi possível ler as pastas de fotos do período:\n{erro}", periodo

    return resultados, None, periodo


class AplicacaoVerificacaoUnificada:
    def __init__(self, root):
        self.root = root
        self.root.title("Verificação de Boletins e Fotos")
        self.root.geometry("1150x700")
        self.registros_boletins = []
        self.registros_fotos = []
        self.rhs_disponiveis = {}
        self.periodos_por_opcao = {}
        self.periodos_ano = []

        self._configurar_estilo()
        self._criar_cabecalho()
        self._criar_controles()
        self._criar_abas()

        self.lbl_periodo.config(text="Período: carregando regiões...")
        self.root.after(100, self.carregar_rhs)

    def _configurar_estilo(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("LimpaRio.TNotebook", background="#F8FAFC")
        style.configure(
            "LimpaRio.TNotebook.Tab",
            width=16,
            padding=(12, 8),
            font=("Segoe UI", 10, "bold"),
            background="#F1F5F9",
            foreground="#1E293B",
        )
        style.map(
            "LimpaRio.TNotebook.Tab",
            background=[("selected", "#4FB3C5")],
            foreground=[("selected", "#1E293B")],
        )

    def _criar_cabecalho(self):
        frame = tk.Frame(self.root, bg="#FFFFFF", height=82)
        frame.pack_propagate(False)
        frame.pack(fill=tk.X)
        tk.Frame(frame, bg="#4FB3C5", height=4).pack(fill=tk.X)

        logo_caminho = (
            Path(__file__).resolve().parent.parent
            / ".github" / "skills" / "limpa-rio-dev" / "resources"
            / "limpario_png_transparente2.png"
        )
        if logo_caminho.is_file():
            try:
                self.logo = tk.PhotoImage(file=str(logo_caminho)).subsample(3, 3)
                tk.Label(frame, image=self.logo, bg="#FFFFFF").pack(side=tk.LEFT, padx=12, pady=4)
            except tk.TclError:
                pass

        titulo = tk.Label(
            frame,
            text="Verificação de Vistorias",
            bg="#FFFFFF",
            fg="#003B73",
            font=("Segoe UI", 16, "bold"),
        )
        titulo.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

    def _criar_controles(self):
        frame = ttk.LabelFrame(self.root, text=" Opções de Seleção ")
        frame.pack(fill=tk.X, padx=10, pady=(8, 5))

        ttk.Label(frame, text="RH:", font=("Calibri", 10, "bold")).grid(row=0, column=0, padx=6, pady=8)
        self.cb_rh = ttk.Combobox(frame, state="readonly", width=18)
        self.cb_rh.grid(row=0, column=1, padx=6, pady=8)
        self.cb_rh.bind("<<ComboboxSelected>>", self.atualizar_periodos)

        ttk.Label(frame, text="Ano:", font=("Calibri", 10, "bold")).grid(row=0, column=2, padx=6, pady=8)
        self.cb_ano = ttk.Combobox(frame, values=ANOS_DISPONIVEIS, state="readonly", width=8)
        self.cb_ano.set("2026")
        self.cb_ano.grid(row=0, column=3, padx=6, pady=8)
        self.cb_ano.bind("<<ComboboxSelected>>", self.atualizar_periodos)

        self.lbl_selecao_periodo = ttk.Label(frame, text="Mês:", font=("Calibri", 10, "bold"))
        self.lbl_selecao_periodo.grid(row=0, column=4, padx=6, pady=8)
        self.cb_periodo = ttk.Combobox(frame, state="readonly", width=26)
        self.cb_periodo.grid(row=0, column=5, padx=6, pady=8)

        ttk.Label(frame, text="Tipo de Vistoria:", font=("Calibri", 10, "bold")).grid(row=0, column=6, padx=6, pady=8)
        self.cb_vistoria = ttk.Combobox(frame, values=["Manual", "Mecânico"], state="readonly", width=12)
        self.cb_vistoria.set("Manual")
        self.cb_vistoria.grid(row=0, column=7, padx=6, pady=8)

        self.btn_consultar = ttk.Button(frame, text="Consultar", command=self.executar_consulta)
        self.btn_consultar.grid(row=0, column=8, padx=10, pady=8)

        self.lbl_periodo = ttk.Label(frame, text="Período: -", font=("Calibri", 10, "italic"))
        self.lbl_periodo.grid(row=1, column=0, columnspan=9, padx=8, pady=(0, 8), sticky=tk.W)

    def _criar_abas(self):
        self.notebook = ttk.Notebook(self.root, style="LimpaRio.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.notebook.bind("<<NotebookTabChanged>>", self._aba_alterada)

        self.aba_boletins = ttk.Frame(self.notebook)
        self.aba_fotos = ttk.Frame(self.notebook)
        self.notebook.add(self.aba_boletins, text="Boletins")
        self.notebook.add(self.aba_fotos, text="Fotos")

        self._criar_tabela_boletins()
        self._criar_tabela_fotos()

    def _criar_tabela_boletins(self):
        paned = ttk.PanedWindow(self.aba_boletins, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)
        frame_tabela = ttk.Frame(paned)
        paned.add(frame_tabela, weight=3)

        scroll_y = ttk.Scrollbar(frame_tabela, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(frame_tabela, orient=tk.HORIZONTAL)
        self.colunas_boletins = ["RH", "Tipo de Vistoria", "Município", "Corpo Hídrico", "Quantidade"]
        self.tabela_boletins = ttk.Treeview(
            frame_tabela, columns=self.colunas_boletins, show="headings",
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set,
        )
        scroll_y.config(command=self.tabela_boletins.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.config(command=self.tabela_boletins.xview)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tabela_boletins.pack(fill=tk.BOTH, expand=True)

        larguras = {"RH": 130, "Tipo de Vistoria": 140, "Município": 180, "Corpo Hídrico": 240, "Quantidade": 70}
        for col in self.colunas_boletins:
            self.tabela_boletins.heading(col, text=col)
            alinhamento = tk.CENTER if col in ["Quantidade", "RH", "Tipo de Vistoria"] else tk.W
            self.tabela_boletins.column(col, width=larguras[col], anchor=alinhamento)

        frame_detalhes = ttk.LabelFrame(paned, text=" Lista Detalhada dos Arquivos do Local Selecionado ")
        paned.add(frame_detalhes, weight=2)
        scroll_txt = ttk.Scrollbar(frame_detalhes, orient=tk.VERTICAL)
        self.txt_boletins = tk.Text(frame_detalhes, yscrollcommand=scroll_txt.set, wrap=tk.WORD, font=("Consolas", 10))
        scroll_txt.config(command=self.txt_boletins.yview)
        scroll_txt.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_boletins.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.txt_boletins.insert(tk.END, "Selecione a RH, o tipo de vistoria e clique em Consultar.")

        self.tabela_boletins.bind("<<TreeviewSelect>>", self.ao_selecionar_boletim)

    def _criar_tabela_fotos(self):
        paned = ttk.PanedWindow(self.aba_fotos, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)
        frame_tabela = ttk.Frame(paned)
        paned.add(frame_tabela, weight=3)

        scroll_y = ttk.Scrollbar(frame_tabela, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(frame_tabela, orient=tk.HORIZONTAL)
        self.colunas_fotos = ["RH", "Tipo de Vistoria", "Município", "Corpo Hídrico", "Quantidade"]
        self.tabela_fotos = ttk.Treeview(
            frame_tabela, columns=self.colunas_fotos, show="headings",
            yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set,
        )
        scroll_y.config(command=self.tabela_fotos.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.config(command=self.tabela_fotos.xview)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tabela_fotos.pack(fill=tk.BOTH, expand=True)

        larguras = {"RH": 120, "Tipo de Vistoria": 140, "Município": 180, "Corpo Hídrico": 260, "Quantidade": 90}
        for col in self.colunas_fotos:
            self.tabela_fotos.heading(col, text=col)
            alinhamento = tk.CENTER if col in ["Quantidade", "RH", "Tipo de Vistoria"] else tk.W
            self.tabela_fotos.column(col, width=larguras[col], anchor=alinhamento)

        frame_detalhes = ttk.LabelFrame(paned, text=" Lista Detalhada dos Arquivos do Local Selecionado ")
        paned.add(frame_detalhes, weight=2)
        scroll_txt = ttk.Scrollbar(frame_detalhes, orient=tk.VERTICAL)
        self.txt_fotos = tk.Text(frame_detalhes, yscrollcommand=scroll_txt.set, wrap=tk.WORD, font=("Consolas", 10))
        scroll_txt.config(command=self.txt_fotos.yview)
        scroll_txt.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_fotos.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.txt_fotos.insert(tk.END, "Clique em uma linha para ver o detalhamento dos boletins.")

        self.tabela_fotos.bind("<<TreeviewSelect>>", self.ao_selecionar_foto)

    def _aba_alterada(self, event=None):
        aba = self.notebook.index(self.notebook.select())
        if aba == 0:
            self.root.title("Verificação de Boletins")
            self.btn_consultar.config(text="Consultar Boletins")
        else:
            self.root.title("Verificação de Fotos")
            self.btn_consultar.config(text="Consultar Fotos")

    def carregar_rhs(self):
        self.rhs_disponiveis = listar_rhs_disponiveis(CAMINHO_RAIZ_REDE)
        if self.rhs_disponiveis:
            nomes_rhs = list(self.rhs_disponiveis)
            self.cb_rh["values"] = nomes_rhs
            self.cb_rh.set(nomes_rhs[0])
            self.atualizar_periodos()
        else:
            self.cb_rh["values"] = []
            self.lbl_periodo.config(text="Período: caminho de rede não encontrado")

    def atualizar_periodos(self, event=None):
        rh_nome = self.cb_rh.get()
        pasta_rh_nome = self.rhs_disponiveis.get(rh_nome)
        if not pasta_rh_nome or not self.cb_ano.get():
            return

        caminho_rh = Path(CAMINHO_RAIZ_REDE) / pasta_rh_nome
        ano = int(self.cb_ano.get())
        self.lbl_periodo.config(text="Período: -")
        try:
            self.periodos_ano = listar_periodos_disponiveis(caminho_rh, ano)
        except OSError as erro:
            self.periodos_ano = []
            messagebox.showerror("Erro", f"Não foi possível listar os períodos da RH selecionada:\n{erro}")
        self.periodos_por_opcao = {}

        if ano == 2024:
            self.lbl_selecao_periodo.config(text="Período:")
            self.periodos_por_opcao = {nome: periodo for _, nome, periodo in self.periodos_ano}
        else:
            self.lbl_selecao_periodo.config(text="Mês:")
            for data_inicio, nome, caminho in self.periodos_ano:
                if data_inicio.year == ano:
                    self.periodos_por_opcao[MESES[data_inicio.month - 1]] = (nome, caminho)

        opcoes = list(self.periodos_por_opcao)
        self.cb_periodo["values"] = opcoes
        self.cb_periodo.set(opcoes[-1] if opcoes else "")
        if not opcoes:
            self.lbl_periodo.config(text=f"Período: nenhum disponível para {ano}")

    def avisar_periodo_sem_divisao(self):
        if self.cb_ano.get() != "2024" or self.cb_rh.get() != "RH III":
            return True
        caminho_periodo = self.periodos_por_opcao.get(self.cb_periodo.get())
        if not caminho_periodo:
            return True
        try:
            if possui_divisao_vistoria(caminho_periodo):
                return True
        except OSError as erro:
            messagebox.showerror("Erro", f"Não foi possível verificar a estrutura do período:\n{erro}")
            return False

        messagebox.showwarning(
            "Atenção — RH III / 2024",
            "Este período não separa as pastas por tipo de vistoria. "
            "Pastas com 'manual' são consideradas manuais; as demais, mecânicas. "
            "Verifique os resultados na íntegra.",
        )
        return True

    def executar_consulta(self):
        rh = self.cb_rh.get()
        tipo = self.cb_vistoria.get()
        if not rh or rh not in self.rhs_disponiveis:
            messagebox.showwarning("Aviso", "Selecione uma RH válida.")
            return

        periodo_selecionado = self.periodos_por_opcao.get(self.cb_periodo.get())
        if not periodo_selecionado:
            messagebox.showwarning("Aviso", "Selecione um período ou mês disponível.")
            return

        if int(self.cb_ano.get()) == 2024:
            periodo, caminho_periodo = self.cb_periodo.get(), periodo_selecionado
        else:
            periodo, caminho_periodo = periodo_selecionado

        caminho_periodo = Path(caminho_periodo)
        if not self.avisar_periodo_sem_divisao():
            return

        aba = self.notebook.index(self.notebook.select())
        if aba == 0:
            registros, erro, periodo = listar_boletins_pdfs(caminho_periodo, rh, tipo, periodo)
            if erro:
                messagebox.showerror("Erro na Consulta", erro)
                self.lbl_periodo.config(text="Período: Não encontrado")
                return
            self._preencher_boletins(registros, periodo)
        else:
            registros, erro, periodo = escanear_fotos_rede(caminho_periodo, rh, tipo, periodo)
            if erro:
                messagebox.showerror("Erro", erro)
                self.lbl_periodo.config(text="Período: Não encontrado")
                return
            self._preencher_fotos(registros, periodo)

    def _preencher_boletins(self, registros, periodo):
        self.lbl_periodo.config(text=f"Período: {periodo}")
        self.registros_boletins = registros
        for item in self.tabela_boletins.get_children():
            self.tabela_boletins.delete(item)
        for linha in registros:
            self.tabela_boletins.insert("", tk.END, values=[linha[col] for col in self.colunas_boletins])
        self.txt_boletins.delete("1.0", tk.END)
        self.txt_boletins.insert(tk.END, "Clique em uma linha da tabela acima para ver os arquivos em detalhes.")

    def _preencher_fotos(self, registros, periodo):
        self.lbl_periodo.config(text=f"Período: {periodo}")
        self.registros_fotos = registros
        for item in self.tabela_fotos.get_children():
            self.tabela_fotos.delete(item)
        for linha in registros:
            self.tabela_fotos.insert("", tk.END, values=[linha[col] for col in self.colunas_fotos])
        self.txt_fotos.delete("1.0", tk.END)
        self.txt_fotos.insert(tk.END, "Clique em uma linha para ver o detalhamento diário de fotos.")

    def ao_selecionar_boletim(self, event):
        item_selecionado = self.tabela_boletins.selection()
        if not item_selecionado:
            return
        valores = self.tabela_boletins.item(item_selecionado[0], "values")
        rh, tipo_vist, municipio, corpo_hidrico, Quantidade = valores
        registro = next(
            (
                linha for linha in self.registros_boletins
                if linha["RH"] == rh
                and linha["Tipo de Vistoria"] == tipo_vist
                and linha["Município"] == municipio
                and linha["Corpo Hídrico"] == corpo_hidrico
            ),
            None,
        )
        arquivos_str = registro["Nomes dos Arquivos"] if registro else ""

        self.txt_boletins.delete("1.0", tk.END)
        self.txt_boletins.insert(tk.END, f"VISTORIA: {tipo_vist.upper()} | MUNICÍPIO: {municipio} | CORPO HÍDRICO: {corpo_hidrico} | TOTAL: {Quantidade} PDF(s)\n")
        self.txt_boletins.insert(tk.END, "-" * 90 + "\n\n")
        if arquivos_str and "Nenhum PDF" not in arquivos_str:
            for idx, arq in enumerate(arquivos_str.split(" | "), start=1):
                self.txt_boletins.insert(tk.END, f"{idx:02d}. {arq}\n")
        else:
            self.txt_boletins.insert(tk.END, "Nenhum arquivo PDF encontrado na pasta Boletim.")

    def ao_selecionar_foto(self, event):
        item_selecionado = self.tabela_fotos.selection()
        if not item_selecionado:
            return
        valores = self.tabela_fotos.item(item_selecionado[0], "values")
        municipio, corpo_hidrico = valores[2], valores[3]
        linha = next(
            (
                registro for registro in self.registros_fotos
                if registro["Município"] == municipio and registro["Corpo Hídrico"] == corpo_hidrico
            ),
            None,
        )

        self.txt_fotos.delete("1.0", tk.END)
        self.txt_fotos.insert(tk.END, f"MUNICÍPIO: {municipio} | CORPO HÍDRICO: {corpo_hidrico}\n")
        self.txt_fotos.insert(tk.END, "=" * 80 + "\n\n")
        if linha is not None and linha["_dados_brutos"]:
            for data, Quantidade in sorted(linha["_dados_brutos"].items()):
                self.txt_fotos.insert(tk.END, f" 📂 Pasta [{data}]  --->  {Quantidade} foto(s)\n")
        else:
            self.txt_fotos.insert(tk.END, "Nenhuma subpasta de data/foto encontrada nesta localização.")

if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacaoVerificacaoUnificada(root)
    root.mainloop()
