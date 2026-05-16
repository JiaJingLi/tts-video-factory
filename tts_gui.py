import os
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, scrolledtext, ttk

import requests

# API地址
TTS_API = "http://127.0.0.1:9880/tts"

# 默认参考音频
DEFAULT_PROMPT_TEXT = "叫我李老师或者老李都无所谓"


def find_ref_audio():
    """自动查找3-10秒的参考音频"""
    slicer_dir = "G:/GPT-SoVITS/output/my_voice/slicer_opt"
    if not os.path.exists(slicer_dir):
        return None

    import wave
    for f in os.listdir(slicer_dir):
        filepath = os.path.join(slicer_dir, f)
        try:
            with wave.open(filepath, "rb") as wf:
                duration = wf.getnframes() / wf.getframerate()
                if 3 <= duration <= 10:
                    return filepath
        except:
            pass
    return None


class TtsGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AI配音工厂 - 本地版")
        self.root.geometry("700x750")

        self.ref_audio = find_ref_audio()
        self.is_generating = False

        # 默认保存目录
        self.save_dir = "G:/tts-video-factory/outputs"

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # ===== 文字输入 =====
        ttk.Label(main, text="输入文字:").pack(anchor=tk.W)
        self.text_input = scrolledtext.ScrolledText(main, height=5, font=("Microsoft YaHei", 11))
        self.text_input.pack(fill=tk.X, pady=(0, 10))
        self.text_input.insert("1.0", "你好，欢迎使用AI配音工厂，这是一段测试语音。")

        # ===== 参考音频 =====
        ref_frame = ttk.LabelFrame(main, text="参考音频（GPT-SoVITS）", padding=5)
        ref_frame.pack(fill=tk.X, pady=(0, 10))

        self.ref_audio_var = tk.StringVar(value=self.ref_audio or "未找到")
        ttk.Label(ref_frame, textvariable=self.ref_audio_var, wraplength=500).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(ref_frame, text="选择", command=self._browse_ref).pack(side=tk.RIGHT)

        # ===== 提示文本 =====
        ttk.Label(main, text="参考音频对应的文字:").pack(anchor=tk.W)
        self.prompt_text = tk.StringVar(value=DEFAULT_PROMPT_TEXT)
        ttk.Entry(main, textvariable=self.prompt_text, width=60).pack(fill=tk.X, pady=(0, 10))

        # ===== 保存设置 =====
        save_frame = ttk.LabelFrame(main, text="保存设置", padding=5)
        save_frame.pack(fill=tk.X, pady=(0, 10))

        # 保存目录
        dir_frame = ttk.Frame(save_frame)
        dir_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(dir_frame, text="保存目录:").pack(side=tk.LEFT)
        self.save_dir_var = tk.StringVar(value=self.save_dir)
        ttk.Entry(dir_frame, textvariable=self.save_dir_var, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Button(dir_frame, text="浏览", command=self._browse_save_dir).pack(side=tk.RIGHT)

        # 文件名
        name_frame = ttk.Frame(save_frame)
        name_frame.pack(fill=tk.X)
        ttk.Label(name_frame, text="文件名:").pack(side=tk.LEFT)
        self.filename_var = tk.StringVar(value="audio")
        ttk.Entry(name_frame, textvariable=self.filename_var, width=30).pack(side=tk.LEFT, padx=5)
        ttk.Label(name_frame, text="(自动添加时间戳和扩展名)").pack(side=tk.LEFT)

        # ===== 输出格式 =====
        fmt_frame = ttk.Frame(main)
        fmt_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(fmt_frame, text="输出格式:").pack(side=tk.LEFT)
        self.output_format = tk.StringVar(value="wav")
        for fmt in ["wav", "mp3"]:
            ttk.Radiobutton(fmt_frame, text=fmt.upper(), variable=self.output_format, value=fmt).pack(side=tk.LEFT, padx=10)

        # ===== 高级参数 =====
        adv_frame = ttk.LabelFrame(main, text="高级参数", padding=5)
        adv_frame.pack(fill=tk.X, pady=(0, 10))

        # 语速
        speed_frame = ttk.Frame(adv_frame)
        speed_frame.pack(fill=tk.X, pady=2)
        ttk.Label(speed_frame, text="语速因子:").pack(side=tk.LEFT)
        self.speed_factor = tk.DoubleVar(value=1.0)
        ttk.Scale(speed_frame, from_=0.5, to=2.0, variable=self.speed_factor, orient=tk.HORIZONTAL).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.speed_label = ttk.Label(speed_frame, text="1.0")
        self.speed_label.pack(side=tk.LEFT)
        self.speed_factor.trace_add("write", lambda *args: self.speed_label.config(text=f"{self.speed_factor.get():.1f}"))

        # Temperature
        temp_frame = ttk.Frame(adv_frame)
        temp_frame.pack(fill=tk.X, pady=2)
        ttk.Label(temp_frame, text="随机性:").pack(side=tk.LEFT)
        self.temperature = tk.DoubleVar(value=1.0)
        ttk.Scale(temp_frame, from_=0.1, to=2.0, variable=self.temperature, orient=tk.HORIZONTAL).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.temp_label = ttk.Label(temp_frame, text="1.0")
        self.temp_label.pack(side=tk.LEFT)
        self.temperature.trace_add("write", lambda *args: self.temp_label.config(text=f"{self.temperature.get():.1f}"))

        # Seed
        seed_frame = ttk.Frame(adv_frame)
        seed_frame.pack(fill=tk.X, pady=2)
        ttk.Label(seed_frame, text="随机种子:").pack(side=tk.LEFT)
        self.seed = tk.IntVar(value=-1)
        ttk.Entry(seed_frame, textvariable=self.seed, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(seed_frame, text="(-1=随机, 固定值可复现相同效果)").pack(side=tk.LEFT)

        # ===== 生成按钮 =====
        self.btn_generate = ttk.Button(main, text="生成配音", command=self._start_generate)
        self.btn_generate.pack(fill=tk.X, pady=(0, 10))

        # ===== 进度 =====
        self.progress_label = ttk.Label(main, text="就绪")
        self.progress_label.pack(anchor=tk.W)

        # ===== 日志 =====
        ttk.Label(main, text="日志:").pack(anchor=tk.W)
        self.log_text = scrolledtext.ScrolledText(main, height=8, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _browse_ref(self):
        path = filedialog.askopenfilename(
            title="选择参考音频",
            filetypes=[("音频文件", "*.wav *.mp3"), ("所有文件", "*.*")]
        )
        if path:
            self.ref_audio = path
            self.ref_audio_var.set(path)

    def _browse_save_dir(self):
        path = filedialog.askdirectory(title="选择保存目录")
        if path:
            self.save_dir_var.set(path)

    def _log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def _start_generate(self):
        if self.is_generating:
            return

        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            messagebox.showerror("错误", "请输入文字")
            return

        if not self.ref_audio:
            messagebox.showerror("错误", "请选择参考音频")
            return

        self.is_generating = True
        self.btn_generate.config(state=tk.DISABLED)
        self.progress_label.config(text="正在生成...")

        thread = threading.Thread(target=self._generate, daemon=True)
        thread.start()

    def _generate(self):
        text = self.text_input.get("1.0", tk.END).strip()
        output_format = self.output_format.get()

        try:
            self._log(f"开始生成: {text[:50]}...")

            # 构建请求
            payload = {
                "text": text,
                "text_lang": "zh",
                "ref_audio_path": self.ref_audio,
                "prompt_text": self.prompt_text.get(),
                "prompt_lang": "zh",
                "speed_factor": self.speed_factor.get(),
                "temperature": self.temperature.get(),
                "seed": self.seed.get(),
            }

            self._log(f"调用GPT-SoVITS API...")
            start_time = time.time()
            resp = requests.post(TTS_API, json=payload, timeout=600)
            elapsed = time.time() - start_time

            if resp.status_code == 200:
                # 生成文件名
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{self.filename_var.get()}_{timestamp}.{output_format}"
                save_dir = self.save_dir_var.get()
                os.makedirs(save_dir, exist_ok=True)
                save_path = os.path.join(save_dir, filename)

                # 保存文件
                with open(save_path, "wb") as f:
                    f.write(resp.content)

                self._log(f"生成完成! 耗时: {elapsed:.2f}秒")
                self._log(f"文件大小: {len(resp.content)} bytes")
                self._log(f"已保存: {save_path}")

                # 显示成功提示
                messagebox.showinfo("成功", f"音频已生成!\n\n保存位置: {save_path}\n耗时: {elapsed:.2f}秒")
            else:
                self._log(f"错误: {resp.text[:200]}")
                messagebox.showerror("错误", f"生成失败: {resp.text[:200]}")

        except Exception as e:
            self._log(f"异常: {str(e)}")
            messagebox.showerror("错误", str(e))
        finally:
            self.is_generating = False
            self.root.after(0, lambda: self.btn_generate.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.progress_label.config(text="就绪"))


if __name__ == "__main__":
    root = tk.Tk()
    app = TtsGUI(root)
    root.mainloop()
