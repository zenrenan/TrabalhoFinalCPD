import pandas as pd
import pickle
import os

#nomes dos arquivos
ARQUIVO_CSV = 'Motor_Vehicle_Collisions_-_Crashes.csv'
FILE_ACIDENTES = 'acidentes.bin'
FILE_VEICULOS = 'veiculos.bin'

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

#teste para verificar se as leituras estão corretas
def ler_amostra(arq_acidentes, arq_veiculos, limite=10):
    if os.path.exists(arq_acidentes):
        print(f"\nLendo os primeiros {limite} Acidentes \n")
        with open(arq_acidentes, 'rb') as f:
            count = 0
            while count < limite:
                try:
                    posicao_inicial = f.tell()
                    registro = pickle.load(f)
                    print(f"Posição: {posicao_inicial} | Dados: {registro}")
                    count += 1
                except EOFError:
                    break
    else:
        print(f"Arquivo {arq_acidentes} não encontrado")
        
    if os.path.exists(arq_veiculos):
        print(f"\n--- Lendo os primeiros {limite} Veículos ---")
        with open(arq_veiculos, 'rb') as f:
            count = 0
            while count < limite:
                try:
                    registro = pickle.load(f)
                    print(f"Veículo do Acidente {registro['id_acidente']}: {registro['tipo']} ({registro['causa']})")
                    count += 1
                except EOFError:
                    break
    else:
        print(f"Arquivo {arq_veiculos} não encontrado")

def buscar_por_offset(arquivo, offset):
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

    with open(FILE_ACIDENTES, 'wb') as f_acidentes, open(FILE_VEICULOS, 'wb') as f_veiculos:

        reader = pd.read_csv(ARQUIVO_CSV, usecols=cols, chunksize=50000, dtype=TIPOS_COLUNAS)
        
        total_acidentes = 0
        total_veiculos = 0

        for chunk in reader:
            #limpa todas as linhas vazias que não deveriam ser vazias
            chunk = chunk.dropna(subset=['COLLISION_ID', 'BOROUGH', 'ZIP CODE'])
            
            #converte os str para int
            chunk['COLLISION_ID'] = pd.to_numeric(chunk['COLLISION_ID'], errors='coerce').astype(int)
            #converte o str para int e zera tudo que não puder ser convertido para int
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
                            'id_acidente': row['COLLISION_ID'], 
                            'tipo': str(tipo_veiculo).strip().upper(),
                            'causa': str(causa).strip().upper() if pd.notna(causa) else 'UNSPECIFIED'
                        }
                        pickle.dump(veiculo, f_veiculos)
                        total_veiculos += 1

            print(f"Processado: {total_acidentes} acidentes e {total_veiculos} veículos...")

    print("-" * 30)
    print(f"Arquivo '{FILE_ACIDENTES}' gerado com {total_acidentes} registros.")
    print(f"Arquivo '{FILE_VEICULOS}' gerado com {total_veiculos} registros.")

if __name__ == "__main__":
    if os.path.exists(ARQUIVO_CSV):
        processar_dados()
    else:
        print(f"Erro: Coloque o arquivo {ARQUIVO_CSV} na pasta.")

    ler_amostra(FILE_ACIDENTES, FILE_VEICULOS, 10) 
    
    if os.path.exists(FILE_ACIDENTES):
        dado = buscar_por_offset(FILE_ACIDENTES, 0)
        print(f"\nTeste acesso ao byte 0: {dado}\n")
    else:
        print("\nErro ao buscar offset\n")