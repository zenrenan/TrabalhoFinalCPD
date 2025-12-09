import pandas as pd
import pickle
import os
import bisect
import sys
from dataclasses import dataclass
from collections import defaultdict

# limite da recursão
sys.setrecursionlimit(10000)

# nomes dos arquivos
ARQUIVO_CSV = 'Motor_Vehicle_Collisions_-_Crashes.csv'
FILE_ACIDENTES = 'acidentes.bin'
FILE_VEICULOS = 'veiculos.bin'
ARQUIVO_INDICE_ID = 'indice_id.idx'
ARQUIVO_INDICE_BAIRRO = 'indice_bairro.idx'
ARQUIVO_INDICE_DATA = 'indice_data.idx'
ARQUIVO_INDICE_VEICULOS = 'indice_veiculos.idx'
ARQUIVO_INDICE_ESTATISTICAS = 'indice_estatisticas.idx'

@dataclass
class Acidente:
    id: int
    data: int
    data_original: str
    hora: str
    bairro: str
    cep: int
    feridos: int
    mortos: int

@dataclass
class Veiculo:
    id_acidente: int
    tipo: str
    causa: str
    
@dataclass
class EstatisticaBairro:
    bairro: str
    total_acidentes: int = 0
    total_feridos: int = 0
    total_mortos: int = 0

    @property
    def media_feridos(self):
        return self.total_feridos / self.total_acidentes if self.total_acidentes > 0 else 0
# arvores
class NoBPlus:
    def __init__(self, eh_folha=False):
        self.eh_folha = eh_folha
        self.chaves = []
        self.valores = []
        self.proximo = None 

    def __getstate__(self):
        state = self.__dict__.copy()
        state['proximo'] = None
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)

class ArvoreBPlus:
    def __init__(self, ordem=500):
        self.raiz = NoBPlus(eh_folha=True)
        self.ordem = ordem

    # reconstroi a lista depois de sair do disco
    def reconstruir_ligacoes(self):
        self._prev_leaf = None
        self.religa_recursivamente(self.raiz)
    
    # liga de novo recursivamente
    def religa_recursivamente(self, no):
        if no.eh_folha:
            if self._prev_leaf:
                self._prev_leaf.proximo = no
            self._prev_leaf = no
            no.proximo = None
        else:
            for filho in no.valores:
                self.religa_recursivamente(filho)

    # insere utilizando as propriedades da Bplus
    def inserir(self, chave, valor):
        raiz = self.raiz
        if len(raiz.chaves) == (2 * self.ordem) - 1:
            nova_raiz = NoBPlus()
            self.raiz = nova_raiz
            nova_raiz.valores.append(raiz)
            self.dividir_filho(nova_raiz, 0)
            self.inserir_nao_cheio(nova_raiz, chave, valor)
        else:
            self.inserir_nao_cheio(raiz, chave, valor)

    def inserir_nao_cheio(self, no, chave, valor):
        if no.eh_folha:
            pos = bisect.bisect_left(no.chaves, chave)
            no.chaves.insert(pos, chave)
            no.valores.insert(pos, valor)
        else:
            pos = bisect.bisect_right(no.chaves, chave)
            if len(no.valores[pos].chaves) == (2 * self.ordem) - 1:
                self.dividir_filho(no, pos)
                if chave > no.chaves[pos]:
                    pos += 1
            self.inserir_nao_cheio(no.valores[pos], chave, valor)

    def dividir_filho(self, pai, i):
        t = self.ordem
        filho = pai.valores[i]
        novo_no = NoBPlus(eh_folha=filho.eh_folha)
        
        if filho.eh_folha:
            meio = t
            novo_no.chaves = filho.chaves[meio:]
            novo_no.valores = filho.valores[meio:]
            filho.chaves = filho.chaves[:meio]
            filho.valores = filho.valores[:meio]
            
            novo_no.proximo = filho.proximo
            filho.proximo = novo_no
            
            pai.chaves.insert(i, novo_no.chaves[0])
            pai.valores.insert(i + 1, novo_no)
        else:
            meio = t - 1
            novo_no.chaves = filho.chaves[meio+1:]
            novo_no.valores = filho.valores[meio+1:]
            chave_sobe = filho.chaves[meio]
            filho.chaves = filho.chaves[:meio]
            filho.valores = filho.valores[:meio+1]
            pai.chaves.insert(i, chave_sobe)
            pai.valores.insert(i + 1, novo_no)

    def buscar(self, chave):
        no = self.raiz
        # desce toda a arvore
        while not no.eh_folha:
            i = bisect.bisect_right(no.chaves, chave)
            no = no.valores[i]
        
        # procura a chave
        for i, k in enumerate(no.chaves):
            if k == chave:
                return no.valores[i]
        return None

    def buscar_todos(self, chave):
        resultados = []
        no = self.raiz
        while not no.eh_folha:
            i = bisect.bisect_left(no.chaves, chave)
            no = no.valores[i]
            
        pos = bisect.bisect_left(no.chaves, chave)
        curr = no
        while curr:
            for i in range(pos, len(curr.chaves)):
                if curr.chaves[i] == chave:
                    resultados.append(curr.valores[i])
                elif curr.chaves[i] > chave:
                    return resultados
            curr = curr.proximo
            pos = 0
        return resultados

    def buscar_faixa(self, chave_inicio, chave_fim):
        resultados = []
        no = self.raiz
        while not no.eh_folha:
            i = bisect.bisect_left(no.chaves, chave_inicio)
            no = no.valores[i]
            
        pos = bisect.bisect_left(no.chaves, chave_inicio)
        curr = no
        
        while curr:
            for i in range(pos, len(curr.chaves)):
                k = curr.chaves[i]
                if k > chave_fim:
                    return resultados
                if k >= chave_inicio:
                    resultados.append(curr.valores[i])
            curr = curr.proximo
            pos = 0
        return resultados

# colunas utilizadas
TIPOS_COLUNAS = {
    'COLLISION_ID': str, 
    'BOROUGH': str,
    'ZIP CODE': str,
    'NUMBER OF PERSONS INJURED': float, 
    'NUMBER OF PERSONS KILLED': float,
    'VEHICLE TYPE CODE 1': str,
    'CONTRIBUTING FACTOR VEHICLE 1': str,
    'VEHICLE TYPE CODE 2': str,
    'CONTRIBUTING FACTOR VEHICLE 2': str,
    'VEHICLE TYPE CODE 3': str,
    'CONTRIBUTING FACTOR VEHICLE 3': str,
    'VEHICLE TYPE CODE 4': str,
    'CONTRIBUTING FACTOR VEHICLE 4': str,
    'VEHICLE TYPE CODE 5': str,
    'CONTRIBUTING FACTOR VEHICLE 5': str
}

def buscar_por_offset(arquivo, offset):
    with open(arquivo, 'rb') as f:
        f.seek(offset)
        return pickle.load(f)

# teste usado apenas para ver se está lendo corretamente
def ler_amostra(arq_acidentes, arq_veiculos, limite=5):
    ids = []
    if os.path.exists(arq_acidentes):
        print(f"\n--- Amostra de Acidentes ---")
        with open(arq_acidentes, 'rb') as f:
            for _ in range(limite):
                try:
                    reg = pickle.load(f)
                    # Usa .get() para evitar crash se o arquivo for antigo
                    data_display = reg.get('data_original', reg.get('data', 'N/A'))
                    print(f"ID: {reg['id']} | Data: {data_display} | Bairro: {reg['bairro']}")
                    ids.append(reg['id'])
                except EOFError: break
    return ids

# usado para ordenar as datas melhor depois
def data_para_int(data_str):
    try:
        if isinstance(data_str, str) and '/' in data_str:
            m, d, y = data_str.split('/')
            return int(f"{y}{m.zfill(2)}{d.zfill(2)}")
        return 0
    except:
        return 0

def processar_dados():
    cols = [
        'COLLISION_ID', 'BOROUGH', 'ZIP CODE', 'CRASH DATE', 'CRASH TIME',
        'NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED',
        'VEHICLE TYPE CODE 1', 'CONTRIBUTING FACTOR VEHICLE 1',
        'VEHICLE TYPE CODE 2', 'CONTRIBUTING FACTOR VEHICLE 2',
        'VEHICLE TYPE CODE 3', 'CONTRIBUTING FACTOR VEHICLE 3',
        'VEHICLE TYPE CODE 4', 'CONTRIBUTING FACTOR VEHICLE 4',
        'VEHICLE TYPE CODE 5', 'CONTRIBUTING FACTOR VEHICLE 5'
    ]

    print(f"Iniciando processamento de {ARQUIVO_CSV}...")

    with open(FILE_ACIDENTES, 'wb') as f_acidentes, open(FILE_VEICULOS, 'wb') as f_veiculos:
        reader = pd.read_csv(ARQUIVO_CSV, usecols=cols, chunksize=50000, dtype=TIPOS_COLUNAS)
        
        total_acidentes = 0
        total_veiculos = 0

        for chunk in reader:
            # limpa todas as linhas vazias que não deveriam ser vazias
            chunk = chunk.dropna(subset=['COLLISION_ID', 'BOROUGH', 'CRASH DATE'])
            # converte os str para int
            chunk['COLLISION_ID'] = pd.to_numeric(chunk['COLLISION_ID'], errors='coerce').astype(int)
            # converte o str para int e zera tudo que não puder ser convertido para int
            chunk['ZIP CODE'] = pd.to_numeric(chunk['ZIP CODE'], errors='coerce').fillna(0).astype(int)
            chunk['NUMBER OF PERSONS INJURED'] = chunk['NUMBER OF PERSONS INJURED'].fillna(0).astype(int)
            chunk['NUMBER OF PERSONS KILLED'] = chunk['NUMBER OF PERSONS KILLED'].fillna(0).astype(int)

            for row in chunk.to_dict('records'):
                acidente = {
                    'id': row['COLLISION_ID'],
                    'data': (row['CRASH DATE']),
                    'data_original': row['CRASH DATE'],
                    'hora': row['CRASH TIME'],
                    'bairro': str(row['BOROUGH']).strip().upper(),
                    'cep': row['ZIP CODE'],
                    'feridos': row['NUMBER OF PERSONS INJURED'],
                    'mortos': row['NUMBER OF PERSONS KILLED']
                }
                pickle.dump(acidente, f_acidentes)
                total_acidentes += 1

                for i in range(1, 6):
                    tipo_veiculo = row.get(f'VEHICLE TYPE CODE {i}')
                    causa = row.get(f'CONTRIBUTING FACTOR VEHICLE {i}')
                    
                    if pd.notna(tipo_veiculo) and str(tipo_veiculo).strip() != '':
                        veiculo = Veiculo(
                            id_acidente=row['COLLISION_ID'], 
                            tipo=str(tipo_veiculo).strip().upper(),
                            causa=str(causa).strip().upper() if pd.notna(causa) else 'UNSPECIFIED'
                        )
                        pickle.dump(veiculo, f_veiculos)
                        total_veiculos += 1
            
            print(f"Processado: {total_acidentes} acidentes e {total_veiculos} veículos...")

    print("-" * 30)
    print(f"Arquivos binários gerados com sucesso.")

def criar_indices_do_zero():
    print("\n--- Criando Índices ---")

    estatisticas_por_bairro = defaultdict(lambda: EstatisticaBairro(bairro=""))
    
    idxs = {
        'id': ArvoreBPlus(500),
        'bairro': ArvoreBPlus(500),
        'data': ArvoreBPlus(500),
        'veiculos': ArvoreBPlus(500),
        'estatisticas': ArvoreBPlus(500)
    }

    # indexa os acidentes
    if os.path.exists(FILE_ACIDENTES):
        print("Indexando Acidentes e Calculando Estatísticas... ")
        with open(FILE_ACIDENTES, 'rb') as f:
            count = 0
            while True:
                try:
                    offset = f.tell()
                    reg = pickle.load(f)

                    data_key = data_para_int(reg['data'])
                                              
                    idxs['id'].inserir(reg['id'], offset)
                    idxs['bairro'].inserir(reg['bairro'], offset)
                    idxs['data'].inserir(data_key, offset)

                    bairro_chave = reg['bairro']
                    est = estatisticas_por_bairro[bairro_chave]
                    est.bairro = bairro_chave
                    est.total_acidentes += 1
                    est.total_feridos += reg['feridos']
                    est.total_mortos += reg['mortos']
                    
                    count += 1
                    if count % 50000 == 0: print(f"  {count} acidentes indexados...")
                except EOFError:
                    break

    print("Indexando Estatísticas Agregadas...")
    for bairro, stats_obj in estatisticas_por_bairro.items():
        idxs['estatisticas'].inserir(bairro, stats_obj)
    
    # indexa veiculos
    if os.path.exists(FILE_VEICULOS):
        print("Indexando Veículos...")
        with open(FILE_VEICULOS, 'rb') as f:
            count = 0
            while True:
                try:
                    offset = f.tell()
                    reg = pickle.load(f)
                    idxs['veiculos'].inserir(reg.id_acidente, offset)
                    
                    count += 1
                    if count % 50000 == 0: print(f"  {count} veículos indexados...")
                except EOFError:
                    break

    print("Salvando índices no disco...")
    
    with open(ARQUIVO_INDICE_ID, 'wb') as f: 
        pickle.dump(idxs['id'], f)
    with open(ARQUIVO_INDICE_BAIRRO, 'wb') as f: 
        pickle.dump(idxs['bairro'], f)
    with open(ARQUIVO_INDICE_DATA, 'wb') as f:
        pickle.dump(idxs['data'], f)
    with open(ARQUIVO_INDICE_VEICULOS, 'wb') as f: 
        pickle.dump(idxs['veiculos'], f)
    
    return idxs

def carregar_indices():
    indices = {}

    arquivos = {
        'id': ARQUIVO_INDICE_ID,
        'bairro': ARQUIVO_INDICE_BAIRRO,
        'data': ARQUIVO_INDICE_DATA,
        'veiculos': ARQUIVO_INDICE_VEICULOS,
        'estatisticas': ARQUIVO_INDICE_ESTATISTICAS
    }
    
    precisa_criar = False
    for tipo, arquivo in arquivos.items():
        if os.path.exists(arquivo):
            print(f"Carregando índice de {tipo}...")
            try:
                with open(arquivo, 'rb') as f:
                    arvore = pickle.load(f)
                    # reconstroi as ligacoes apos criar
                    arvore.reconstruir_ligacoes()
                    indices[tipo] = arvore
            except Exception as e:
                print(f"Erro ao ler {tipo} ({e}). Recriando todos...")
                precisa_criar = True
                break
        else:
            print(f"Índice de {tipo} não encontrado.")
            precisa_criar = True
    
    if precisa_criar:
        return criar_indices_do_zero()
    
    return indices

if __name__ == "__main__":
    
    precisa_processar = False
    if not os.path.exists(FILE_ACIDENTES):
        precisa_processar = True
            
    if precisa_processar:
        arquivos_para_remover = [
            FILE_ACIDENTES, FILE_VEICULOS,
            ARQUIVO_INDICE_ID, ARQUIVO_INDICE_BAIRRO,
            ARQUIVO_INDICE_DATA, ARQUIVO_INDICE_VEICULOS,
            ARQUIVO_INDICE_ESTATISTICAS
        ]
        
        for arq in arquivos_para_remover:
            if os.path.exists(arq):
                try: 
                    os.remove(arq)
                except: 
                    pass

        if os.path.exists(ARQUIVO_CSV):
            processar_dados()
        else:
            print(f"Erro: Coloque o arquivo {ARQUIVO_CSV} na pasta.")
            exit()

    indices = carregar_indices()
    # sugestoes_ids = ler_amostra(FILE_ACIDENTES, FILE_VEICULOS, limite=5)

    while True:
        print("\n" + "-"*50)
        print("      SISTEMA DE BUSCA - ACIDENTES NOVA YORK")
        print("-"*50)
        print("1. Buscar acidente por ID")
        print("2. Buscar acidentes por Bairro")
        print("3. Buscar acidentes por Data (Faixa)")
        print("4. Listar veículos de um acidente")
        print("5. Estatísticas (Média de feridos por Bairro)")
        print("0. Sair")
        # print(f"Dica de IDs: {sugestoes_ids}")
        print("-"*50)
        opcao = input("\nEscolha uma opção: ")
        
        if opcao == '0': 
            break
        
        elif opcao == '1':
            try:
                uid = int(input("Digite o ID: "))
                offset = indices['id'].buscar(uid)
                if offset is not None:
                    reg = buscar_por_offset(FILE_ACIDENTES, offset)
                    print(f"✅ ENCONTRADO:\n{reg}")
                else: 
                    print("❌ Não encontrado.")
            except ValueError: 
                print("ID inválido.")

        elif opcao == '2':
            bairro = input("Digite o Bairro (ex: BROOKLYN): ").strip().upper()
            offsets = indices['bairro'].buscar_todos(bairro)
            print(f"\nForam encontrados {len(offsets)} acidentes em {bairro}.")
            
            if len(offsets) > 0:
                ver = input("Deseja ver os registros? (S/N): ")
                if ver.upper() == 'S':
                    idx = 0
                    while idx < len(offsets):
                        limit = min(idx + 10, len(offsets))
                        print(f"\n--- Exibindo {idx+1} até {limit} de {len(offsets)} ---")
                        for off in offsets[idx:limit]:
                            reg = buscar_por_offset(FILE_ACIDENTES, off)
                            print(f"ID: {reg.id} | Data: {reg.data_original} | Bairro: {reg.bairro} | Feridos: {reg.feridos}")
                        
                        idx += 10
                        if idx < len(offsets):
                            if input("\nVer mais 10? (s/n): ").upper() != 'S':
                                break
                        else: 
                            print("\n ------ Fim da lista ------")

        elif opcao == '3':
            print("Formato: MM/DD/YYYY")
            d1_str = input("Data Inicial: ").strip()
            d2_str = input("Data Final:   ").strip()
            d1_int = data_para_int(d1_str)
            d2_int = data_para_int(d2_str)
            
            if d1_int > 0 and d2_int > 0:
                offsets = indices['data'].buscar_faixa(d1_int, d2_int)
                print(f"\nEncontrados {len(offsets)} acidentes.")
                
                if len(offsets) > 0:
                    ver = input("Deseja ver os registros? (S/N): ")
                    if ver.upper() == 'S':
                        idx = 0
                        while idx < len(offsets):
                            limit = min(idx + 10, len(offsets))
                            print(f"\n--- Exibindo {idx+1} até {limit} de {len(offsets)} ---")
                            for off in offsets[idx:limit]:
                                reg = buscar_por_offset(FILE_ACIDENTES, off)
                                print(f"ID: {reg['id']} | Data: {reg['data_original']} | Bairro: {reg['bairro']} | Feridos: {reg['feridos']}")
                            
                            idx += 10
                            if idx < len(offsets):
                                if input("\nVer mais 10? (S/N): ").upper() != 'S': 
                                    break
                            else: 
                                print("\n--- Fim da lista ---")
            else: 
                print("Data inválida.")

        elif opcao == '4':
            try:
                uid = int(input("ID do Acidente: "))
                offsets = indices['veiculos'].buscar_todos(uid)
                if offsets:
                    print(f"\nVeículos do acidente {uid}:")
                    for off in offsets:
                        v = buscar_por_offset(FILE_VEICULOS, off)
                        print(f"Tipo: {v.tipo} | Causa: {v.causa}")
                else: 
                    print("Nenhum veículo encontrado.")
            except ValueError: 
                print("ID inválido.")

        elif opcao == '5':
            bairro = input("Digite o Bairro: ").strip().upper()
            stats_obj = indices ['estatisticas'].buscar(bairro)
            
            if stats_obj is None:
                print("Bairro '{bairro}' não encontrado ou sem registro.")
            else:
                print(f"\n📊 {bairro}: Total Acidentes: {stats_obj.total_acidentes} | Total Feridos: {stats_obj.total_feridos} | Média de feridos: {stats_obj.media_feridos:.2f}")
        else:
            print("Opção inválida.")
