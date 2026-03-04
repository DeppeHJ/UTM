UTM Interface Application
=========================

Panduan Penggunaan
------------------

1. Menjalankan Aplikasi:
   - Buka folder 'bin'.
   - Cari dan jalankan file 'UTM_Interface.exe'.
   - Pastikan perangkat keras terhubung ke port USB sebelum atau sesudah membuka aplikasi.

2. Struktur Folder:
   - /bin    : Folder utama berisi file aplikasi (executable) dan pustaka yang dibutuhkan.
               JANGAN memisahkan file .exe dari folder ini.
   - /src    : Berisi kode sumber Python (utm.py, dll) untuk keperluan pengembangan atau referensi.
   - /assets : Folder untuk menyimpan aset gambar/icon (jika ada).
   - /docs   : Dokumentasi dan panduan.

3. Persyaratan Sistem:
   - Windows 10/11
   - Driver Serial (CH340/CP2102) untuk mikrokontroler harus sudah terinstal.

4. Troubleshooting:
   - Jika aplikasi tidak terbuka, pastikan antivirus tidak memblokir file .exe.
   - Jika tema tidak muncul, pastikan folder '_internal' atau dependensi di dalam 'bin' lengkap.

Dibuat otomatis oleh Build Script.
