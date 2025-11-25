import pandas as pd
import pickle
import os

# --- CONFIGURAÇÕES ---
INPUT_CSV = 'Motor_Vehicle_Collisions_-_Crashes.csv'
FILE_ACIDENTES = 'acidentes.bin'
FILE_VEICULOS = 'veiculos.bin'

class GerenciadorArquivos:
    def __init__(self, arquivo_acidentes, arquivo_veiculos):
        self.arq_acidentes = arquivo_acidentes
        self.arq_veiculos = arquivo_veiculos

    def ler_todos_sequencialmente(self, limite=10):
        """
        Lê os arquivos sequencialmente (como uma fita).
        Útil para listagens completas ou para criar os índices iniciais.
        """
        print(f"\n--- Lendo os primeiros {limite} Acidentes ---")
        with open(self.arq_acidentes, 'rb') as f:
            count = 0
            while count < limite:
                try:
                    # O pickle.load lê exatamente UM objeto e avança o cursor
                    registro = pickle.load(f)
                    print(f"Posição (Offset): {f.tell()} | Dados: {registro}")
                    count += 1
                except EOFError:
                    break
        
        print(f"\n--- Lendo os primeiros {limite} Veículos ---")
        with open(self.arq_veiculos, 'rb') as f:
            count = 0
            while count < limite:
                try:
                    registro = pickle.load(f)
                    print(f"Veículo do Acidente {registro['id_acidente']}: {registro['tipo']} ({registro['causa']})")
                    count += 1
                except EOFError:
                    break

    def buscar_por_offset(self, arquivo, offset):
        """
        Simula o ACESSO ALEATÓRIO (Random Access).
        É isso que a Árvore B+ vai usar: ela dá o 'offset', e nós pulamos direto lá.
        """
        with open(arquivo, 'rb') as f:
            f.seek(offset) # Pula instantaneamente para o local do dado
            return pickle.load(f)

def processar_dados():
    # Definir colunas necessárias para carregar apenas o que importa
    # Mapeamos as 5 colunas de veículos possíveis no CSV
    cols = [
        'COLLISION_ID', 'BOROUGH', 'ZIP CODE', 
        'CRASH DATE', 'CRASH TIME',
        'NUMBER OF PERSONS INJURED', 'NUMBER OF PERSONS KILLED',
        'VEHICLE TYPE CODE 1', 'CONTRIBUTING FACTOR VEHICLE 1',
        'VEHICLE TYPE CODE 2', 'CONTRIBUTING FACTOR VEHICLE 2',
        'VEHICLE TYPE CODE 3', 'CONTRIBUTING FACTOR VEHICLE 3',
        'VEHICLE TYPE CODE 4', 'CONTRIBUTING FACTOR VEHICLE 4',
        'VEHICLE TYPE CODE 5', 'CONTRIBUTING FACTOR VEHICLE 5'
    ]

    print(f"Iniciando processamento de {INPUT_CSV}...")

    # Abrir os dois arquivos binários para escrita
    with open(FILE_ACIDENTES, 'wb') as f_acidentes, \
         open(FILE_VEICULOS, 'wb') as f_veiculos:

        # Ler em blocos (chunks) para não estourar a memória (Requisito de eficiência)
        reader = pd.read_csv(INPUT_CSV, usecols=cols, chunksize=50000, low_memory=False)
        
        total_acidentes = 0
        total_veiculos = 0

        for chunk in reader:
            # --- LIMPEZA DE DADOS (Data Cleaning) ---
            
            # 1. Remover acidentes sem ID ou sem Localização (Requisito do seu grupo)
            chunk = chunk.dropna(subset=['COLLISION_ID', 'BOROUGH', 'ZIP CODE'])
            
            # 2. Padronização de Tipos
            chunk['COLLISION_ID'] = chunk['COLLISION_ID'].astype(int)
            chunk['ZIP CODE'] = pd.to_numeric(chunk['ZIP CODE'], errors='coerce').fillna(0).astype(int)
            chunk['NUMBER OF PERSONS INJURED'] = chunk['NUMBER OF PERSONS INJURED'].fillna(0).astype(int)
            chunk['NUMBER OF PERSONS KILLED'] = chunk['NUMBER OF PERSONS KILLED'].fillna(0).astype(int)

            # Iterar linha a linha do bloco limpo
            for row in chunk.to_dict('records'):
                
                # --- GRAVAR ACIDENTE ---
                acidente = {
                    'id': row['COLLISION_ID'],
                    'data': row['CRASH DATE'],
                    'hora': row['CRASH TIME'],
                    'bairro': str(row['BOROUGH']).strip().upper(),
                    'cep': row['ZIP CODE'],
                    'feridos': row['NUMBER OF PERSONS INJURED'],
                    'mortos': row['NUMBER OF PERSONS KILLED']
                }
                pickle.dump(acidente, f_acidentes)
                total_acidentes += 1

                # --- GRAVAR VEÍCULOS (Extração 1:N) ---
                # O CSV tem colunas "VEHICLE TYPE CODE X". Vamos varrer de 1 a 5.
                for i in range(1, 6):
                    tipo_veiculo = row.get(f'VEHICLE TYPE CODE {i}')
                    causa = row.get(f'CONTRIBUTING FACTOR VEHICLE {i}')
                    
                    # Se existe um veículo nesta coluna, grava no arquivo de veículos
                    if pd.notna(tipo_veiculo) and str(tipo_veiculo).strip() != '':
                        veiculo = {
                            'id_acidente': row['COLLISION_ID'], # FK para ligar ao acidente
                            'tipo': str(tipo_veiculo).strip().upper(),
                            'causa': str(causa).strip().upper() if pd.notna(causa) else 'UNSPECIFIED'
                        }
                        pickle.dump(veiculo, f_veiculos)
                        total_veiculos += 1

            print(f"Processado: {total_acidentes} acidentes e {total_veiculos} veículos...")

    print("-" * 30)
    print("CONCLUSÃO DA ETAPA 2:")
    print(f"Arquivo '{FILE_ACIDENTES}' gerado com {total_acidentes} registros.")
    print(f"Arquivo '{FILE_VEICULOS}' gerado com {total_veiculos} registros.")

if __name__ == "__main__":
    if os.path.exists(INPUT_CSV):
        processar_dados()
    else:
        print(f"Erro: Coloque o arquivo {INPUT_CSV} na pasta.")

if __name__ == "__main__":
    gerenciador = GerenciadorArquivos('acidentes.bin', 'veiculos.bin')
    
    # 1. Teste de leitura sequencial (Varredura)
    gerenciador.ler_todos_sequencialmente()
    
    # 2. Teste simulado de Acesso Direto (ex: Suponha que o índice disse que há um dado no byte 0)
    print("\n--- Teste de Acesso Direto (Simulando o Índice) ---")
    try:
        dado = gerenciador.buscar_por_offset('acidentes.bin', 0)
        print(f"Li direto do byte 0: {dado}")
    except:
        print("Arquivo ainda não existe.")