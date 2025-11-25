import pandas as pd
import pickle
import os

ARQUIVO_CSV = 'Motor_Vehicle_Collisions_-_Crashes.csv'
FILE_ACIDENTES = 'acidentes.bin'
FILE_VEICULOS = 'veiculos.bin'

class GerenciadorArquivos:
    def __init__(self, arquivo_acidentes, arquivo_veiculos):
        self.arq_acidentes = arquivo_acidentes
        self.arq_veiculos = arquivo_veiculos

    def ler_todos_sequencialmente(self, limite=10):
        print(f"\n--- Lendo os primeiros {limite} Acidentes ---")
        with open(self.arq_acidentes, 'rb') as f:
            count = 0
            while count < limite:
                try:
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
        with open(arquivo, 'rb') as f:
            f.seek(offset)
            return pickle.load(f)

def processar_dados():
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

    print(f"Iniciando processamento de {ARQUIVO_CSV}...")

    with open(FILE_ACIDENTES, 'wb') as f_acidentes, \
         open(FILE_VEICULOS, 'wb') as f_veiculos:

        reader = pd.read_csv(ARQUIVO_CSV, usecols=cols, chunksize=50000, low_memory=False)
        
        total_acidentes = 0
        total_veiculos = 0

        for chunk in reader:
            chunk = chunk.dropna(subset=['COLLISION_ID', 'BOROUGH', 'ZIP CODE'])
            
            chunk['COLLISION_ID'] = chunk['COLLISION_ID'].astype(int)
            chunk['ZIP CODE'] = pd.to_numeric(chunk['ZIP CODE'], errors='coerce').fillna(0).astype(int)
            chunk['NUMBER OF PERSONS INJURED'] = chunk['NUMBER OF PERSONS INJURED'].fillna(0).astype(int)
            chunk['NUMBER OF PERSONS KILLED'] = chunk['NUMBER OF PERSONS KILLED'].fillna(0).astype(int)

            for row in chunk.to_dict('records'):
                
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

                for i in range(1, 6):
                    tipo_veiculo = row.get(f'VEHICLE TYPE CODE {i}')
                    causa = row.get(f'CONTRIBUTING FACTOR VEHICLE {i}')
                    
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
    if os.path.exists(ARQUIVO_CSV):
        processar_dados()
    else:
        print(f"Erro: Coloque o arquivo {ARQUIVO_CSV} na pasta.")

    gerenciador = GerenciadorArquivos('acidentes.bin', 'veiculos.bin')
    
    gerenciador.ler_todos_sequencialmente()
    
    if os.path.exists('acidentes.bin'):
        dado = gerenciador.buscar_por_offset('acidentes.bin', 0)
        print(f"Li direto do byte 0: {dado}")
    else:
        print("Arquivo 'acidentes.bin' ainda não existe. Rode o processamento primeiro.")