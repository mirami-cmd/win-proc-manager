import tkinter as tk
from tkinter import ttk, messagebox
import psutil
import threading
import time

class ProcManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Process Manager")
        self.root.geometry("900x500")

        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=5)

        ttk.Label(top_frame, text="Filter:").pack(side=tk.LEFT)
        self.filter_var = tk.StringVar()
        self.filter_var.trace("w", lambda *a: self.refresh())
        ttk.Entry(top_frame, textvariable=self.filter_var, width=30).pack(side=tk.LEFT, padx=5)

        ttk.Button(top_frame, text="Refresh", command=self.refresh).pack(side=tk.LEFT, padx=2)
        ttk.Button(top_frame, text="Kill Process", command=self.kill_process).pack(side=tk.LEFT, padx=2)
        ttk.Button(top_frame, text="End Tree", command=self.kill_tree).pack(side=tk.LEFT, padx=2)

        self.refresh_rate = tk.StringVar(value="2")
        ttk.Label(top_frame, text="Auto-refresh (s):").pack(side=tk.LEFT, padx=(10, 2))
        ttk.Entry(top_frame, textvariable=self.refresh_rate, width=4).pack(side=tk.LEFT)
        ttk.Button(top_frame, text="Set", command=self.set_auto_refresh).pack(side=tk.LEFT, padx=2)

        columns = ("pid", "name", "cpu", "memory", "status", "username")
        self.tree = ttk.Treeview(main_frame, columns=columns, show="headings", height=25)
        self.tree.heading("pid", text="PID")
        self.tree.heading("name", text="Name")
        self.tree.heading("cpu", text="CPU %")
        self.tree.heading("memory", text="Memory MB")
        self.tree.heading("status", text="Status")
        self.tree.heading("username", text="Username")
        self.tree.column("pid", width=60)
        self.tree.column("name", width=200)
        self.tree.column("cpu", width=80)
        self.tree.column("memory", width=100)
        self.tree.column("status", width=80)
        self.tree.column("username", width=150)

        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.status_label = ttk.Label(main_frame, text="Ready")
        self.status_label.pack(anchor="w", pady=5)

        self.auto_refresh_id = None
        self.refresh()

    def get_processes(self):
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status", "username"]):
            try:
                pinfo = proc.info
                name = pinfo["name"] or ""
                filter_text = self.filter_var.get().lower()
                if filter_text and filter_text not in name.lower():
                    continue
                mem_mb = pinfo["memory_info"].rss / (1024 * 1024) if pinfo["memory_info"] else 0
                processes.append((
                    pinfo["pid"],
                    name,
                    pinfo["cpu_percent"] or 0,
                    mem_mb,
                    pinfo["status"] or "",
                    pinfo["username"] or ""
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return sorted(processes, key=lambda x: x[3], reverse=True)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        procs = self.get_processes()
        for p in procs:
            self.tree.insert("", tk.END, values=p)
        self.status_label.config(text=f"Processes: {len(procs)}")

    def kill_process(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Select a process")
            return
        item = self.tree.item(sel[0])
        pid = item["values"][0]
        name = item["values"][1]

        if messagebox.askyesno("Confirm", f"Kill {name} (PID: {pid})?"):
            try:
                proc = psutil.Process(pid)
                proc.terminate()
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def kill_tree(self):
        sel = self.tree.selection()
        if not sel:
            return
        item = self.tree.item(sel[0])
        pid = item["values"][0]
        try:
            proc = psutil.Process(pid)
            children = proc.children(recursive=True)
            total = len(children) + 1
            if messagebox.askyesno("Confirm", f"End process tree ({total} processes)?"):
                for child in children:
                    try:
                        child.terminate()
                    except:
                        pass
                proc.terminate()
                self.refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def set_auto_refresh(self):
        if self.auto_refresh_id:
            self.root.after_cancel(self.auto_refresh_id)
        try:
            sec = int(self.refresh_rate.get())
            if sec > 0:
                self._auto_refresh(sec)
        except:
            pass

    def _auto_refresh(self, sec):
        self.refresh()
        self.auto_refresh_id = self.root.after(sec * 1000, self._auto_refresh, sec)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    ProcManager().run()
