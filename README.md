# Verificação de Boletins e Fotos de Vistoria

Aplicativo desktop em Python para consultar boletins em PDF e registros fotográficos de vistorias de campo. A ferramenta lê as pastas da rede e apresenta os resultados em uma interface gráfica, sem alterar os arquivos consultados.

## Funcionalidades

- **Duas verificações em um aplicativo:** escolha entre as abas **Boletins** e **Fotos**.
- **Filtros compartilhados:** selecione Região Hidrográfica (RH), ano, período e tipo de vistoria (**Manual** ou **Mecânico**).
- **Verificação de boletins:** conta arquivos PDF e apresenta seus nomes ao selecionar um local na tabela.
- **Verificação de fotos:** conta imagens nas subpastas de fotos e permite consultar a quantidade por pasta/data ao selecionar um local.
- **Nomenclaturas flexíveis:** reconhece variações de pastas de boletins, como `Boletim`, `Boletins`, `BTV` e `BVP`, e de fotos, como `Foto`, `Fotos` e `Fotografias`.
- **Tratamento especial para RH III em 2024:** considera a estrutura sem separação por tipo de vistoria (Manual ou Mecânico) e avisa o usuário.

## Requisitos

- Windows.
- Python 3.8 ou superior, com Tkinter disponível.
- Acesso à unidade de rede usada para armazenar as vistorias. O caminho configurado inicialmente é:
  `M:\001 - Vistorias de Campo`

O aplicativo usa a biblioteca padrão do Python e não requer `pandas` ou `openpyxl`.
