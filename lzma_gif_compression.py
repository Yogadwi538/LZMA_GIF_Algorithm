import os
import lzma
import csv
from PIL import Image
import numpy as np
from math import log10

INPUT_FOLDER = "dataset_gif"
LOSSLESS_FOLDER = "output_lossless"
LOSSY_FOLDER = "output_lossy"
CSV_FILE = "hasil_uji.csv"

os.makedirs(LOSSLESS_FOLDER, exist_ok=True)
os.makedirs(LOSSY_FOLDER, exist_ok=True)


def compress_lzma(input_path, output_path):
    with open(input_path, "rb") as f:
        data = f.read()

    compressed_data = lzma.compress(data)

    with open(output_path, "wb") as f:
        f.write(compressed_data)

    return len(data), len(compressed_data)


def decompress_lzma(input_path, output_path):
    with open(input_path, "rb") as f:
        compressed_data = f.read()

    original_data = lzma.decompress(compressed_data)

    with open(output_path, "wb") as f:
        f.write(original_data)


def make_lossy_gif(input_path, output_path, colors=64):
    img = Image.open(input_path)

    # Ambil frame pertama saja agar aman untuk GIF
    img.seek(0)

    # Ubah ke RGB agar tidak membawa masalah transparency/palette
    img = img.convert("RGB")

    # Kurangi jumlah warna untuk lossy compression
    lossy_img = img.quantize(colors=colors)

    # Hapus info transparency yang bisa menyebabkan error
    if "transparency" in lossy_img.info:
        del lossy_img.info["transparency"]

    lossy_img.save(output_path, format="GIF")


def mse_psnr(original_path, compressed_gif_path):
    original = Image.open(original_path).convert("RGB")
    compressed = Image.open(compressed_gif_path).convert("RGB")

    original = original.resize(compressed.size)

    arr1 = np.array(original)
    arr2 = np.array(compressed)

    mse = np.mean((arr1 - arr2) ** 2)

    if mse == 0:
        psnr = float("inf")
    else:
        psnr = 20 * log10(255.0 / np.sqrt(mse))

    return mse, psnr


results = []

for filename in os.listdir(INPUT_FOLDER):
    if filename.lower().endswith(".gif"):
        input_path = os.path.join(INPUT_FOLDER, filename)

        # =========================
        # LOSSLESS COMPRESSION
        # =========================
        lossless_output = os.path.join(
            LOSSLESS_FOLDER, filename + ".xz"
        )

        original_size, lossless_size = compress_lzma(
            input_path, lossless_output
        )

        lossless_ratio = original_size / lossless_size

        # =========================
        # LOSSY COMPRESSION
        # =========================
        lossy_gif_path = os.path.join(
            LOSSY_FOLDER, "lossy_" + filename
        )

        make_lossy_gif(input_path, lossy_gif_path, colors=64)

        lossy_lzma_path = lossy_gif_path + ".xz"

        lossy_gif_size, lossy_lzma_size = compress_lzma(
            lossy_gif_path, lossy_lzma_path
        )

        lossy_ratio = original_size / lossy_lzma_size

        mse, psnr = mse_psnr(input_path, lossy_gif_path)

        results.append([
            filename,
            original_size,
            lossless_size,
            round(lossless_ratio, 2),
            lossy_lzma_size,
            round(lossy_ratio, 2),
            round(mse, 2),
            round(psnr, 2)
        ])

with open(CSV_FILE, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "Nama File",
        "Ukuran Asli Byte",
        "Ukuran Lossless LZMA Byte",
        "Rasio Lossless",
        "Ukuran Lossy LZMA Byte",
        "Rasio Lossy",
        "MSE",
        "PSNR"
    ])
    writer.writerows(results)

print("Proses kompresi selesai.")
print("Hasil uji tersimpan di:", CSV_FILE)