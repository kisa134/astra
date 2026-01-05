# run_astra.py (Точка входа)
from astra_core.kernel import AstraKernel

if __name__ == "__main__":
    # Инстанцируем и запускаем Ядро
    kernel = AstraKernel()
    kernel.run_lifecycle_loop()