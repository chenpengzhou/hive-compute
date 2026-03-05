"""
蜂群算力 - GUI 客户端
支持发包方和矿工角色
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import httpx
from datetime import datetime


class HiveClientGUI:
    """GUI 客户端"""
    
    def __init__(self, api_url="http://localhost:8000"):
        self.api_url = api_url.rstrip("/")
        self.http = httpx.Client(timeout=30.0)
        self.running = False
        self.miner_id = f"miner-{int(time.time())}"
        
        # 角色
        self.role = tk.StringVar(value="publisher")
        
        # 创建窗口
        self.root = tk.Tk()
        self.root.title("蜂群算力客户端")
        self.root.geometry("800x600")
        
        self._build_ui()
        self._start_polling()
    
    def _build_ui(self):
        """构建界面"""
        # 顶部标题
        title = tk.Label(self.root, text="🐝 蜂群算力客户端", font=("微软雅黑", 18, "bold"))
        title.pack(pady=10)
        
        # 角色切换
        role_frame = tk.Frame(self.root)
        role_frame.pack(pady=5)
        
        tk.Radiobutton(role_frame, text="发包方", variable=self.role, value="publisher", 
                       command=self._on_role_change).pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(role_frame, text="矿工", variable=self.role, value="miner",
                       command=self._on_role_change).pack(side=tk.LEFT, padx=10)
        
        # API 地址
        api_frame = tk.Frame(self.root)
        api_frame.pack(pady=5, fill=tk.X, padx=20)
        tk.Label(api_frame, text="API地址:").pack(side=tk.LEFT)
        self.api_entry = tk.Entry(api_frame, width=40)
        self.api_entry.insert(0, self.api_url)
        self.api_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(api_frame, text="连接", command=self._test_connection).pack(side=tk.LEFT)
        
        # 状态栏
        self.status_label = tk.Label(self.root, text="状态: 未连接", fg="gray")
        self.status_label.pack(pady=5)
        
        # 标签页
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 发包方页面
        self._build_publisher_tab()
        
        # 矿工页面
        self._build_miner_tab()
        
        # 日志页面
        self._build_log_tab()
        
        # 底部状态
        self.gpu_label = tk.Label(self.root, text="GPU: 未检测", fg="gray")
        self.gpu_label.pack(pady=5)
    
    def _build_publisher_tab(self):
        """发包方页面"""
        frame = tk.Frame(self.notebook)
        self.notebook.add(frame, text="发包方")
        
        # 创建任务区域
        tk.Label(frame, text="创建新任务", font=("微软雅黑", 12, "bold")).pack(pady=10)
        
        form = tk.Frame(frame)
        form.pack(pady=10)
        
        # 模型哈希
        tk.Label(form, text="模型哈希:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.model_hash = tk.Entry(form, width=40)
        self.model_hash.grid(row=0, column=1, pady=5)
        
        # 模型URL
        tk.Label(form, text="模型URL:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.model_url = tk.Entry(form, width=40)
        self.model_url.grid(row=1, column=1, pady=5)
        
        # 输入样例
        tk.Label(form, text="输入样例:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.input_sample = tk.Entry(form, width=40)
        self.input_sample.grid(row=2, column=1, pady=5)
        
        # 期望输出
        tk.Label(form, text="期望输出:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.expected_output = tk.Entry(form, width=40)
        self.expected_output.grid(row=3, column=1, pady=5)
        
        # 价格
        tk.Label(form, text="价格上限(USDT):").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.max_price = tk.Entry(form, width=20)
        self.max_price.insert(0, "0.5")
        self.max_price.grid(row=4, column=1, sticky=tk.W, pady=5)
        
        tk.Button(form, text="发布任务", command=self._create_task, bg="#4CAF50", fg="white").grid(row=5, column=1, pady=10)
        
        # 任务列表
        tk.Label(frame, text="我的任务", font=("微软雅黑", 12, "bold")).pack(pady=10)
        
        self.task_list = ttk.Treeview(frame, columns=("ID", "状态", "价格", "结果"), show="headings", height=10)
        self.task_list.heading("ID", text="任务ID")
        self.task_list.heading("状态", text="状态")
        self.task_list.heading("价格", text="价格")
        self.task_list.heading("结果", text="结果")
        self.task_list.column("ID", width=200)
        self.task_list.column("状态", width=80)
        self.task_list.column("价格", width=60)
        self.task_list.column("结果", width=200)
        self.task_list.pack(fill=tk.BOTH, expand=True, padx=10)
        
        # 按钮
        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="刷新", command=self._refresh_publisher_tasks).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="确认结果", command=self._confirm_result).pack(side=tk.LEFT, padx=5)
    
    def _build_miner_tab(self):
        """矿工页面"""
        frame = tk.Frame(self.notebook)
        self.notebook.add(frame, text="矿工")
        
        # 任务市场
        tk.Label(frame, text="📋 任务市场（待抢单）", font=("微软雅黑", 12, "bold")).pack(pady=10)
        
        self.market_list = ttk.Treeview(frame, columns=("ID", "模型", "价格", "状态"), show="headings", height=6)
        self.market_list.heading("ID", text="任务ID")
        self.market_list.heading("模型", text="模型哈希")
        self.market_list.heading("价格", text="价格")
        self.market_list.heading("状态", text="状态")
        self.market_list.column("ID", width=180)
        self.market_list.column("模型", width=150)
        self.market_list.column("价格", width=60)
        self.market_list.column("状态", width=80)
        self.market_list.pack(fill=tk.X, padx=10)
        
        tk.Button(frame, text="抢单", command=self._bid_task, bg="#2196F3", fg="white").pack(pady=5)
        
        # 我的任务
        tk.Label(frame, text="🔧 我的任务（执行中）", font=("微软雅黑", 12, "bold")).pack(pady=10)
        
        self.miner_task_list = ttk.Treeview(frame, columns=("ID", "模型", "价格", "状态"), show="headings", height=6)
        self.miner_task_list.heading("ID", text="任务ID")
        self.miner_task_list.heading("模型", text="模型哈希")
        self.miner_task_list.heading("价格", text="价格")
        self.miner_task_list.heading("状态", text="状态")
        self.miner_task_list.column("ID", width=180)
        self.miner_task_list.column("模型", width=150)
        self.miner_task_list.column("price", width=60)
        self.miner_task_list.column("状态", width=80)
        self.miner_task_list.pack(fill=tk.X, padx=10)
        
        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="刷新", command=self._refresh_miner_tasks).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="执行任务", command=self._execute_task, bg="#FF9800", fg="white").pack(side=tk.LEFT, padx=5)
    
    def _build_log_tab(self):
        """日志页面"""
        frame = tk.Frame(self.notebook)
        self.notebook.add(frame, text="日志")
        
        self.log_text = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def _log(self, message):
        """写日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
    
    def _test_connection(self):
        """测试连接"""
        self.api_url = self.api_entry.get().rstrip("/")
        try:
            resp = self.http.get(f"{self.api_url}/health")
            if resp.status_code == 200:
                self.status_label.config(text="状态: ✅ 已连接", fg="green")
                self._log("✅ 连接成功")
            else:
                self.status_label.config(text="状态: ❌ 连接失败", fg="red")
        except Exception as e:
            self.status_label.config(text="状态: ❌ 连接失败", fg="red")
            self._log(f"❌ 连接失败: {e}")
    
    def _on_role_change(self):
        """角色切换"""
        role = self.role.get()
        if role == "publisher":
            self.notebook.select(0)
            self._refresh_publisher_tasks()
        else:
            self.notebook.select(1)
            self._refresh_miner_tasks()
    
    # ========== 发包方功能 ==========
    
    def _create_task(self):
        """创建任务"""
        try:
            data = {
                "model_hash": self.model_hash.get() or "sha256-default",
                "model_url": self.model_url.get() or "ipfs://default",
                "input_sample": self.input_sample.get() or "Hello",
                "expected_output": self.expected_output.get() or "Hi",
                "max_price": float(self.max_price.get() or 0.5),
                "honey_pot_ratio": 0.1
            }
            
            resp = self.http.post(f"{self.api_url}/api/tasks", json=data)
            resp.raise_for_status()
            task = resp.json()
            
            messagebox.showinfo("成功", f"任务创建成功!\nID: {task['id']}")
            self._log(f"✅ 任务创建成功: {task['id']}")
            self._refresh_publisher_tasks()
            
        except Exception as e:
            messagebox.showerror("错误", f"创建失败: {e}")
            self._log(f"❌ 创建任务失败: {e}")
    
    def _refresh_publisher_tasks(self):
        """刷新发包方任务列表"""
        try:
            for item in self.task_list.get_children():
                self.task_list.delete(item)
            
            resp = self.http.get(f"{self.api_url}/api/tasks")
            tasks = resp.json().get("tasks", [])
            
            for task in tasks:
                self.task_list.insert("", tk.END, values=(
                    task["id"][:8] + "...",
                    task["status"],
                    task.get("max_price", 0),
                    (task.get("result") or "")[:30]
                ))
            
            self._log(f"刷新任务列表: {len(tasks)} 个任务")
            
        except Exception as e:
            self._log(f"❌ 刷新失败: {e}")
    
    def _confirm_result(self):
        """确认结果"""
        selection = self.task_list.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择一个任务")
            return
        
        # TODO: 实现确认功能
        messagebox.showinfo("提示", "确认功能开发中")
    
    # ========== 矿工功能 ==========
    
    def _refresh_miner_tasks(self):
        """刷新矿工任务"""
        try:
            # 刷新市场
            for item in self.market_list.get_children():
                self.market_list.delete(item)
            
            resp = self.http.get(f"{self.api_url}/api/tasks/pending")
            tasks = resp.json().get("tasks", [])
            
            for task in tasks:
                self.market_list.insert("", tk.END, values=(
                    task["id"][:8] + "...",
                    task["model_hash"][:16] + "...",
                    task.get("max_price", 0),
                    task["status"]
                ))
            
            # 刷新我的任务
            for item in self.miner_task_list.get_children():
                self.miner_task_list.delete(item)
            
            resp = self.http.get(f"{self.api_url}/api/tasks?miner_id={self.miner_id}")
            tasks = resp.json().get("tasks", [])
            
            for task in tasks:
                self.miner_task_list.insert("", tk.END, values=(
                    task["id"][:8] + "...",
                    task["model_hash"][:16] + "...",
                    task.get("accepted_price", 0),
                    task["status"]
                ))
            
            self._log(f"刷新矿工任务: 市场{len(tasks)}个")
            
        except Exception as e:
            self._log(f"❌ 刷新失败: {e}")
    
    def _bid_task(self):
        """抢单"""
        selection = self.market_list.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择一个任务")
            return
        
        # TODO: 实现抢单
        messagebox.showinfo("提示", "抢单功能开发中")
    
    def _execute_task(self):
        """执行任务"""
        selection = self.miner_task_list.selection()
        if not selection:
            messagebox.showwarning("提示", "请先选择一个任务")
            return
        
        # TODO: 实现执行
        messagebox.showinfo("提示", "执行功能开发中")
    
    # ========== 轮询 ==========
    
    def _start_polling(self):
        """启动轮询"""
        def poll():
            while self.running:
                try:
                    self._test_connection()
                except:
                    pass
                time.sleep(10)
        
        self.running = True
        thread = threading.Thread(target=poll, daemon=True)
        thread.start()
    
    def run(self):
        """运行"""
        self.running = True
        self._test_connection()
        self.root.mainloop()
    
    def stop(self):
        """停止"""
        self.running = False
        self.http.close()
        self.root.destroy()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://localhost:8000")
    args = parser.parse_args()
    
    app = HiveClientGUI(api_url=args.api)
    app.run()


if __name__ == "__main__":
    main()
