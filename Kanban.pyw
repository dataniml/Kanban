import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox
import tkinter.simpledialog
import tempfile, base64, zlib
import json
import os

# Console output at startup
print("Kanban Board v. 1.0\n2025 © Data Animal")

# Transparent icon settings
ICON = zlib.decompress(base64.b64decode('eJxjYGAEQgEBBiDJwZDBy'
                                        'sAgxsDAoAHEQCEGBQaIOAg4sDIgACMUj4JRMApGwQgF/ykEAFXxQRc='))
_, ICON_PATH = tempfile.mkstemp()
with open(ICON_PATH, 'wb') as icon_file:
    icon_file.write(ICON)

# Path file
PATH_FILE = "path.dat"

# Save last path
def save_last_path(filepath):
    try:
        with open(PATH_FILE, "w") as f:
            f.write(filepath)
    except IOError:
        tk.messagebox.showerror("Error", "Failed to save path.")

# Load last path
def load_last_path():
    try:
        with open(PATH_FILE, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return None

# Open function
def openFile(filepath=None):
    if filepath is None:
        filepath = filedialog.askopenfilename(filetypes=(("JSON files","*.json"), ("All files","*.*")))
    if filepath:
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            for i in range(1, 7):
                listbox = globals()[f"listbox{i}"]
                listbox.delete(0, tk.END)
                if f"listbox{i}" in data:
                    for item in data[f"listbox{i}"]:
                        listbox.insert(tk.END, item)
                    listbox.config(height=listbox.size())
            notes.delete(1.0, tk.END)
            if "notes" in data:
                notes.insert(tk.END, data["notes"])
            save_last_path(filepath)
        except (FileNotFoundError, json.JSONDecodeError):
            tk.messagebox.showerror("Error", "Failed to open file.")

# Save as function
def saveFile():
    filepath = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON file",".json"), ("All files","*.*")])
    if filepath:
        data = {}
        for i in range(1, 7):
            listbox = globals()[f"listbox{i}"]
            data[f"listbox{i}"] = listbox.get(0, tk.END)
        notes_content = notes.get(1.0, tk.END).rstrip('\n')
        data["notes"] = notes_content
        try:
            with open(filepath, 'w') as f:
                json.dump(data, f)
            save_last_path(filepath)
        except IOError:
            tk.messagebox.showerror("Error", "Failed to save file.")

# Save function
def save():
    filepath = load_last_path()
    data = {}
    for i in range(1, 7):
        listbox = globals()[f"listbox{i}"]
        data[f"listbox{i}"] = listbox.get(0, tk.END)
    notes_content = notes.get(1.0, tk.END).rstrip('\n')
    data["notes"] = notes_content
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f)
        save_last_path(filepath)
    except:
        saveFile()

# Close function
def closeFile():
    for i in range(1, 7):
        listbox = globals()[f"listbox{i}"]
        listbox.delete(0, tk.END)
        listbox.config(height=listbox.size())
    notes.delete(1.0, tk.END)
    if os.path.exists(PATH_FILE):
        os.remove(PATH_FILE)

# Add operation
def add(listbox):
    toBeAdded = tkinter.simpledialog.askstring("", "Enter operation:")
    if toBeAdded:
        listbox.insert(listbox.size(), toBeAdded)
        listbox.config(height=listbox.size())

# Delete operation
def delete(listbox):
    for i in reversed(listbox.curselection()):
        listbox.delete(i)
    listbox.config(height=listbox.size())

# Move operation
def move(listbox_num):
    selected_items = globals()[f"listbox{listbox_num}"].curselection()
    if not selected_items:
        return

    target_listbox_name = globals()[f"combo{listbox_num}"].get()

    if target_listbox_name == "To do":
        target_listbox = listbox2
    elif target_listbox_name == "In progress":
        target_listbox = listbox3
    elif target_listbox_name == "Review":
        target_listbox = listbox4
    elif target_listbox_name == "Done":
        target_listbox = listbox5
    elif target_listbox_name == "Blocked":
        target_listbox = listbox6
    elif target_listbox_name == "Backlog":
        target_listbox = listbox1
    else:
        return

    items_to_move = [globals()[f"listbox{listbox_num}"].get(i) for i in reversed(selected_items)]
    for item in items_to_move:
        target_listbox.insert(tk.END, item)
    for i in reversed(selected_items):
        globals()[f"listbox{listbox_num}"].delete(i)
    globals()[f"listbox{listbox_num}"].config(height=globals()[f"listbox{listbox_num}"].size())
    target_listbox.config(height=target_listbox.size())

# Windows settings
root = tk.Tk()
root.title("Kanban Board")
root.geometry("850x500")
root.config(bg='#ADD8E6')
root.iconbitmap(default=ICON_PATH)
root.resizable(False, False)

# Menubar settings
menubar = tk.Menu(root)
root.config(menu = menubar)
filemenu = tk.Menu(menubar,tearoff=0)
menubar.add_cascade(label="File",menu=filemenu)
filemenu.add_command(label="Open", command=openFile)
filemenu.add_command(label="Save", command=save)
filemenu.add_command(label="Save as", command=saveFile)
filemenu.add_command(label="Close", command=closeFile)
filemenu.add_separator()
filemenu.add_command(label="Exit", command=quit)

# Tab settings
notebook = ttk.Notebook(root)
tab1 = tk.Frame(notebook, bg='#ADD8E6')
tab2 = tk.Frame(notebook, bg='#ADD8E6')
notebook.add(tab1,text="Kanban table")
notebook.add(tab2,text="Project info")
notebook.pack(expand=True,fill="both")

# Widget settings
backlog = tk.Label(tab1, text="Backlog", font=("Consolas", 18), bg='#ADD8E6')
todo = tk.Label(tab1, text="To do", font=("Consolas", 18), bg='#ADD8E6')
inprogress = tk.Label(tab1, text="In progress", font=("Consolas", 18), bg='#ADD8E6')
review = tk.Label(tab1, text="Review", font=("Consolas", 18), bg='#ADD8E6')
done = tk.Label(tab1, text="Done", font=("Consolas", 18), bg='#ADD8E6')
blocked = tk.Label(tab1, text="Blocked", font=("Consolas", 18), bg='#ADD8E6')

combo1 = ttk.Combobox(tab1, state="readonly", width=7, values=["To do", "In progress", "Review", "Done", "Blocked"])
combo1.current(0)
combo2 = ttk.Combobox(tab1, state="readonly", width=7, values=["Backlog", "In progress", "Review", "Done", "Blocked"])
combo2.current(1)
combo3 = ttk.Combobox(tab1, state="readonly", width=7, values=["Backlog", "To do", "Review", "Done", "Blocked"])
combo3.current(2)
combo4 = ttk.Combobox(tab1, state="readonly", width=7, values=["Backlog", "To do", "In progress", "Done", "Blocked"])
combo4.current(3)
combo5 = ttk.Combobox(tab1, state="readonly", width=7, values=["Backlog", "To do", "In progress", "Review", "Blocked"])
combo5.current(4)
combo6 = ttk.Combobox(tab1, state="readonly", width=7, values=["Backlog", "To do", "In progress", "Review", "Done"])
combo6.current(0)

listbox1 = tk.Listbox(tab1, selectmode='multiple')
listbox1.config(height=listbox1.size())
listbox1.bind('<Delete>', lambda event, listbox=listbox1: delete(listbox))
addBtn1 = tk.Button(tab1, text="Add", command=lambda: add(listbox1))
moveBtn1 = tk.Button(tab1, text="Move", command= lambda: move(1))
delBtn1 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox1))

listbox2 = tk.Listbox(tab1, selectmode='multiple')
listbox2.config(height=listbox2.size())
listbox2.bind('<Delete>', lambda event, listbox=listbox2: delete(listbox))
addBtn2 = tk.Button(tab1, text="Add", command=lambda: add(listbox2))
moveBtn2 = tk.Button(tab1, text="Move", command= lambda: move(2))
delBtn2 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox2))

listbox3 = tk.Listbox(tab1, selectmode='multiple')
listbox3.config(height=listbox3.size())
listbox3.bind('<Delete>', lambda event, listbox=listbox3: delete(listbox))
addBtn3 = tk.Button(tab1, text="Add", command=lambda: add(listbox3))
moveBtn3 = tk.Button(tab1, text="Move", command= lambda: move(3))
delBtn3 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox3))

listbox4 = tk.Listbox(tab1, selectmode='multiple')
listbox4.config(height=listbox4.size())
listbox4.bind('<Delete>', lambda event, listbox=listbox4: delete(listbox))
addBtn4 = tk.Button(tab1, text="Add", command=lambda: add(listbox4))
moveBtn4 = tk.Button(tab1, text="Move", command= lambda: move(4))
delBtn4 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox4))

listbox5 = tk.Listbox(tab1, selectmode='multiple')
listbox5.config(height=listbox5.size())
listbox5.bind('<Delete>', lambda event, listbox=listbox5: delete(listbox))
addBtn5 = tk.Button(tab1, text="Add", command=lambda: add(listbox5))
moveBtn5 = tk.Button(tab1, text="Move", command= lambda: move(5))
delBtn5 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox5))

listbox6 = tk.Listbox(tab1, selectmode='multiple')
listbox6.config(height=listbox6.size())
listbox6.bind('<Delete>', lambda event, listbox=listbox6: delete(listbox))
addBtn6 = tk.Button(tab1, text="Add", command=lambda: add(listbox6))
moveBtn6 = tk.Button(tab1, text="Move", command= lambda: move(6))
delBtn6 = tk.Button(tab1, text="Delete", command=lambda: delete(listbox6))

v = tk.Scrollbar(tab2, orient='vertical')
notes = tk.Text(tab2, yscrollcommand=v.set)
v.config(command=notes.yview)
notes.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
v.grid(row=0, column=1, sticky='ns')
tab2.rowconfigure(0, weight=1)
tab2.columnconfigure(0, weight=1)

# Kanban table widgets
backlog.grid(row=0, column=0, padx=5, pady=5)
listbox1.grid(row=1, column=0, padx=5, pady=5)
addBtn1.grid(row=2, column=0, padx=5, pady=5)
combo1.grid(row=3, column=0, padx=5, pady=5)
moveBtn1.grid(row=4, column=0, padx=5, pady=5)
delBtn1.grid(row=5, column=0, padx=5, pady=5)

todo.grid(row=0, column=2, padx=5, pady=5)
listbox2.grid(row=1, column=2, padx=5, pady=5)
addBtn2.grid(row=2, column=2, padx=5, pady=5)
combo2.grid(row=3, column=2, padx=5, pady=5)
moveBtn2.grid(row=4, column=2, padx=5, pady=5)
delBtn2.grid(row=5, column=2, padx=5, pady=5)

inprogress.grid(row=0, column=4, padx=5, pady=5)
listbox3.grid(row=1, column=4, padx=5, pady=5)
addBtn3.grid(row=2, column=4, padx=5, pady=5)
combo3.grid(row=3, column=4, padx=5, pady=5)
moveBtn3.grid(row=4, column=4, padx=5, pady=5)
delBtn3.grid(row=5, column=4, padx=5, pady=5)

review.grid(row=0, column=6, padx=5, pady=5)
listbox4.grid(row=1, column=6, padx=5, pady=5)
addBtn4.grid(row=2, column=6, padx=5, pady=5)
combo4.grid(row=3, column=6, padx=5, pady=5)
moveBtn4.grid(row=4, column=6, padx=5, pady=5)
delBtn4.grid(row=5, column=6, padx=5, pady=5)

done.grid(row=0, column=8, padx=5, pady=5)
listbox5.grid(row=1, column=8, padx=5, pady=5)
addBtn5.grid(row=2, column=8, padx=5, pady=5)
combo5.grid(row=3, column=8, padx=5, pady=5)
moveBtn5.grid(row=4, column=8, padx=5, pady=5)
delBtn5.grid(row=5, column=8, padx=5, pady=5)

blocked.grid(row=0, column=10, padx=5, pady=5)
listbox6.grid(row=1, column=10, padx=5, pady=5)
addBtn6.grid(row=2, column=10, padx=5, pady=5)
combo6.grid(row=3, column=10, padx=5, pady=5)
moveBtn6.grid(row=4, column=10, padx=5, pady=5)
delBtn6.grid(row=5, column=10, padx=5, pady=5)

if __name__ == "__main__":
    last_path = load_last_path()
    if last_path and os.path.exists(last_path):
        openFile(last_path)
    root.mainloop()