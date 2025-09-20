# punto 1
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkcalendar import DateEntry
import pandas as pd
from fpdf import FPDF
import sys
import threading
from db import create_connection, fetch_all, insert, update, delete
from demo_mode import IS_DEMO_MODE


# ___________________________________________

# punto 2
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Gestión Telecomunicaciones")
        self.root.geometry("1200x700")

        try:
            self.conn = create_connection()
        except RuntimeError as e:
            messagebox.showerror(
                "Error de Conexión",
                f"No se pudo conectar a la base de datos: {e}\n"
                f"Asegúrate de que el servidor está corriendo y las credenciales en .env son correctas."
            )
            sys.exit(1)

        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.configure_styles()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(expand=True, fill="both")

        self.module_config = {
            "Clientes": {"table": "clientes", "pk": "IDCliente", "date_fields": ["FechaNacimiento"]},
            "Contrato": {"table": "contrato", "pk": "IDNumeroContrato", "date_fields": ["FechaInicio", "FechaFin"]},
            "Antenas & Equipos": {"table": "antenasEquiposRed", "pk": "IDRedActivo"},
            "Inventario Equipos": {"table": "inventarioEquipos", "pk": "IDInventario", "image_field": True},
            "Líneas Móviles": {"table": "lineasMoviles", "pk": "IDLinea"},
            "Internet Fijo": {"table": "internetFijo", "pk": "IDServicio",
                              "date_fields": ["FechaInstalacion", "FechaVerificacion"]},
            "Incidencias Técnicas": {"table": "incidenciasTecnicas", "pk": "IDTicket",
                                     "date_fields": ["FechaIncidencia", "FechaResolucion"]},
            "Facturas": {"table": "facturas", "pk": "IDFactura", "date_fields": ["FechaVencimiento"]},
        }

        self.modules_data = {}  # Caché de datos
        self.tree_refs = {}  # Referencias de Treeview
        self.loaded_tabs = set()  # Pestañas ya cargadas

        self.create_modules()
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    # ________________________________________________________________

    # punto 3
    def configure_styles(self):
        self.style.configure('TLabel', font=('Arial', 10))
        self.style.configure('TEntry', font=('Arial', 10))
        self.style.configure('Blue.TButton', font=('Arial', 10, 'bold'), foreground='white', background='#0D47A1',
                             borderwidth=0)
        self.style.map('Blue.TButton', background=[('active', '#1565C0')])
        self.style.configure('Red.TButton', font=('Arial', 10, 'bold'), foreground='white', background='#B71C1C',
                             borderwidth=0)
        self.style.map('Red.TButton', background=[('active', '#E53935')])
        self.style.configure('Gray.TButton', font=('Arial', 10, 'bold'), foreground='white', background='#424242',
                             borderwidth=0)
        self.style.map('Gray.TButton', background=[('active', '#616161')])
        self.style.configure('Green.TButton', font=('Arial', 10, 'bold'), foreground='white', background='#1B5E20',
                             borderwidth=0)
        self.style.map('Green.TButton', background=[('active', '#43A047')])

        self.style.configure('Search.TLabel', font=('Arial', 10, 'bold'))
        self.style.configure('Search.TEntry', font=('Arial', 10), background='#F0F0F0', borderwidth=1, relief="solid")

    # _____________________________________________________________________________

    # punto 4

    def create_modules(self):
        for name, config in self.module_config.items():
            tab_frame = ttk.Frame(self.notebook, padding="10")
            self.notebook.add(tab_frame, text=name)
            self.create_module(tab_frame, name, config)

    # ___________________________________________

    # punto 5
    def create_module(self, parent_frame, title, config):
        table_name = config["table"]
        pk_column = config["pk"]
        date_fields = config.get("date_fields", [])
        image_field = config.get("image_field", False)

        # Obtener columnas desde DB
        cursor = self.conn.cursor()
        cursor.execute(f"DESCRIBE `{table_name}`")
        column_names = [col[0] for col in cursor.fetchall()]
        cursor.close()

        main_frame = ttk.Frame(parent_frame, padding="10")
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text=title, font=("Arial", 14, "bold")).pack(pady=10)

        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill="x", padx=10)

        form_frame = ttk.LabelFrame(top_frame, text="Datos del Registro", padding="10")
        form_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        entries = {}
        for i, lbl in enumerate(column_names):
            ttk.Label(form_frame, text=f"{lbl}:").grid(row=i, column=0, sticky="w", padx=5, pady=4)
            if lbl in date_fields:
                e = DateEntry(form_frame, width=37, date_pattern='yyyy-mm-dd', background='darkblue',
                              foreground='white', borderwidth=2)
            else:
                vcmd = (self.root.register(self.validate_input), '%P', '%W')
                e = ttk.Entry(form_frame, width=40, validate='key', validatecommand=vcmd)
                if "ID" in lbl.upper() or "TELEFONO" in lbl.upper() or "NUMERO" in lbl.upper():
                    e._type = 'num'
                elif "NOMBRE" in lbl.upper() or "APELLIDO" in lbl.upper() or "CIUDAD" in lbl.upper():
                    e._type = 'alpha'
                else:
                    e._type = 'any'
            e.grid(row=i, column=1, pady=4, sticky="w")
            entries[lbl] = e
        # _________________________________________________________________________

        # punto 6

        button_frame = ttk.Frame(top_frame)
        button_frame.pack(side="right", fill="y", padx=(10, 0))

        if image_field:
            ttk.Button(button_frame, text="Subir Imagen", command=self.subir_imagen, style='Green.TButton').pack(
                fill="x", pady=2)
        ttk.Button(button_frame, text="Guardar", command=lambda: self.save_record(table_name, pk_column, entries, tree),
                   style='Blue.TButton').pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Actualizar",
                   command=lambda: self.update_record(table_name, pk_column, entries, tree),
                   style='Blue.TButton').pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Eliminar",
                   command=lambda: self.delete_record(table_name, pk_column, entries, tree),
                   style='Red.TButton').pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Limpiar", command=lambda: self.clear_entries(entries),
                   style='Gray.TButton').pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Importar Excel", command=lambda: self.importar_excel(table_name, tree),
                   style='Green.TButton').pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Exportar PDF", command=lambda: self.exportar_pdf(table_name, tree),
                   style='Green.TButton').pack(fill="x", pady=2)
        # _____________________________________________________________________

        # punto 7

        search_table_frame = ttk.Frame(main_frame, padding="10")
        search_table_frame.pack(fill="both", expand=True, padx=10, pady=(5, 0))

        search_frame = ttk.LabelFrame(search_table_frame, text="Búsqueda Rápida", padding="5")
        search_frame.pack(fill="x", pady=(0, 5))

        ttk.Label(search_frame, text="Buscar:").pack(side="left", padx=(5, 5))
        filter_options = ["Todos"] + column_names
        search_filter_combo = ttk.Combobox(search_frame, values=filter_options, state="readonly", width=15)
        search_filter_combo.set("Todos")
        search_filter_combo.pack(side="left", padx=5)

        search_vcmd = (self.root.register(self.validate_search_input), '%P', '%W')
        search_entry = ttk.Entry(search_frame, width=50, style='Search.TEntry', validate='key',
                                 validatecommand=search_vcmd)
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry._type = 'any'

        tree_frame = ttk.LabelFrame(search_table_frame, text="Registros Existentes", padding="10")
        tree_frame.pack(fill="both", expand=True)
        tree = ttk.Treeview(tree_frame, columns=column_names, show='headings')
        for col in column_names:
            tree.heading(col, text=col.replace("_", " "))
            tree.column(col, width=100)
        tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        # __________________________________________________________________________
        # punto 8
        self.tree_refs[table_name] = tree
        # ________________________________________________________

        # punto 9

        tree.bind('<<TreeviewSelect>>', lambda event: self.on_tree_select(entries, tree))
        search_entry.bind('<KeyRelease>',
                          lambda e: self.search_data(search_filter_combo.get(), search_entry.get(), table_name, tree))
        search_filter_combo.bind('<<ComboboxSelected>>',
                                 lambda e: self.update_search_validation(search_filter_combo.get(), search_entry,
                                                                         table_name, tree))

    # ____________________________________________________

    # punto 10
    def on_tab_changed(self, event):
        tab = self.notebook.select()
        tab_index = self.notebook.index(tab)
        tab_text = self.notebook.tab(tab_index, "text")
        config = self.module_config[tab_text]
        table_name = config["table"]
        if table_name not in self.loaded_tabs:
            self.load_data_async(table_name)
            self.loaded_tabs.add(table_name)

    # __________________________________________________

    # punto 11

    def load_data_async(self, table_name):
        threading.Thread(target=self._load_data_thread, args=(table_name,), daemon=True).start()

    # _____________________________________

    # punto 12

    def _load_data_thread(self, table_name):
        self.modules_data[table_name] = fetch_all(table_name)
        tree = self.tree_refs[table_name]
        self.root.after(0, lambda: self.refresh_treeview(tree, table_name))

    # _____________________________________

    # punto 13

    def validate_input(self, P, W):
        widget = self.root.nametowidget(W)
        validation_type = getattr(widget, '_type', 'any')
        if P == "":
            return True
        if validation_type == 'num':
            return P.isdigit()
        elif validation_type == 'alpha':
            return P.isalpha() or P.isspace()
        else:
            return True

    # ______________________________________________

    # punto 14

    def validate_search_input(self, P, W):
        widget = self.root.nametowidget(W)
        search_type = getattr(widget, '_type', 'any')
        if P == "":
            return True
        if search_type == 'num':
            return P.isdigit()
        elif search_type == 'alpha':
            return P.isalpha() or P.isspace()
        else:
            return True

    # ______________________________________________

    # punto 15

    def update_search_validation(self, selected_column, search_entry, table_name, tree):
        if "ID" in selected_column.upper() or "NUMERO" in selected_column.upper() or "TELEFONO" in selected_column.upper():
            search_entry._type = 'num'
        elif "NOMBRE" in selected_column.upper() or "APELLIDO" in selected_column.upper() or "CIUDAD" in selected_column.upper():
            search_entry._type = 'alpha'
        else:
            search_entry._type = 'any'
        self.search_data(selected_column, search_entry.get(), table_name, tree)

    # _______________________________________________________

    # punto 16

    def refresh_treeview(self, tree, table_name):
        data = self.modules_data.get(table_name, [])
        self.populate_treeview(tree, data)

    # ___________________________________________________

    # punto 17

    def populate_treeview(self, tree, data):
        for item in tree.get_children():
            tree.delete(item)
        if data:
            cols = list(tree["columns"])
            for row in data:
                values = [row.get(col) for col in cols]
                tree.insert('', tk.END, values=values)

    # _________________________________________________

    # punto 18
    def search_data(self, filter_column, query, table_name, tree):
        query = query.lower()
        filtered_data = []
        all_data = self.modules_data.get(table_name, [])
        if filter_column == "Todos":
            filtered_data = [row for row in all_data if
                             any(str(value).lower().find(query) != -1 for value in row.values())]
        else:
            filtered_data = [row for row in all_data if str(row.get(filter_column, '')).lower().find(query) != -1]
        self.populate_treeview(tree, filtered_data)

    # ______________________________________________

    # punto 19

    def save_record(self, table_name, pk_column, entries, tree):
        values = tuple(e.get() for e in entries.values())
        if not all(values):
            messagebox.showerror("Error", "Todos los campos deben estar llenos.")
            return

        if IS_DEMO_MODE:
            messagebox.showinfo("Simulación de Guardado",
                                "¡Acción exitosa! El registro de demostración se guardó virtualmente. La base de datos real no ha sido modificada.")
            self.load_data_async(table_name)
            self.clear_entries(entries)
            return

        try:
            insert(table_name, list(entries.keys()), values)
            messagebox.showinfo("Éxito", "Registro guardado correctamente.")
            self.load_data_async(table_name)
            self.clear_entries(entries)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el registro: {e}")

    # ______________________________________________________

    # punto 20

    def update_record(self, table_name, pk_column, entries, tree):
        selected_item = tree.focus()
        if not selected_item:
            messagebox.showwarning("Advertencia", "Seleccione un registro para actualizar.")
            return
        pk_value = tree.item(selected_item, 'values')[0]
        values = tuple(e.get() for e in entries.values())
        if not all(values):
            messagebox.showerror("Error", "Todos los campos deben estar llenos.")
            return

        if IS_DEMO_MODE:
            messagebox.showinfo("Simulación de Actualización",
                                "¡Acción exitosa! El registro de demostración se actualizó virtualmente. La base de datos real no ha sido modificada.")
            self.load_data_async(table_name)
            return

        try:
            update(table_name, list(entries.keys()), values, pk_column, pk_value)
            messagebox.showinfo("Éxito", "Registro actualizado correctamente.")
            self.load_data_async(table_name)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar el registro: {e}")

    # _________________________________________________________

    # punto 21

    def delete_record(self, table_name, pk_column, entries, tree):
        selected_item = tree.focus()
        if not selected_item:
            messagebox.showwarning("Advertencia", "Seleccione un registro para eliminar.")
            return
        if messagebox.askyesno("Confirmar Eliminación", f"¿Está seguro de eliminar este registro?"):
            if IS_DEMO_MODE:
                messagebox.showinfo("Simulación de Eliminación",
                                    "¡Acción exitosa! El registro de demostración se eliminó virtualmente. La base de datos real no ha sido modificada.")
                self.load_data_async(table_name)
                self.clear_entries(entries)
                return

            pk_value = tree.item(selected_item, 'values')[0]
            try:
                delete(table_name, pk_column, pk_value)
                messagebox.showinfo("Éxito", "Registro eliminado exitosamente.")
                self.load_data_async(table_name)
                self.clear_entries(entries)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar el registro: {e}")

    # ________________________________________________________________________

    # punto 22
    def on_tree_select(self, entries, tree):
        selected_item = tree.focus()
        if selected_item:
            values = tree.item(selected_item, 'values')
            if values:
                cols = list(tree["columns"])
                for i, col in enumerate(cols):
                    entries[col].delete(0, tk.END)
                    entries[col].insert(0, values[i])

    # ________________________________________________________

    # punto 23

    def clear_entries(self, entries):
        for entry in entries.values():
            entry.delete(0, tk.END)

    # _______________________________________

    # punto 24
    def subir_imagen(self):
        file_path = filedialog.askopenfilename(title="Seleccionar imagen",
                                               filetypes=[("Imágenes", "*.png;*.jpg;*.jpeg;*.gif")])
        if file_path:
            messagebox.showinfo("Imagen", f"Imagen seleccionada:\n{file_path}")

    # ______________________________________________________________

    # punto 25

    def importar_excel(self, table_name, tree):
        file_path = filedialog.askopenfilename(title="Importar Excel", filetypes=[("Excel", "*.xlsx;*.xls")])
        if file_path:
            threading.Thread(target=self._importar_excel_thread, args=(file_path,), daemon=True).start()

    # _________________________________________________

    # punto 26

    def _importar_excel_thread(self, file_path):
        try:
            df = pd.read_excel(file_path)
            self.root.after(0, lambda: messagebox.showinfo("Importar", f"Archivo Excel: {file_path}\nFilas: {len(df)}"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error de Importación",
                                                            f"No se pudo leer el archivo Excel: {e}"))

    # ________________________________________________________

    # punto 27
    def exportar_pdf(self, table_name, tree):
        file_path = filedialog.asksaveasfilename(title="Exportar PDF", defaultextension=".pdf",
                                                 filetypes=[("PDF", "*.pdf")])
        if file_path:
            threading.Thread(target=self._exportar_pdf_thread, args=(file_path,), daemon=True).start()

    # _____________________________________________________________________

    # punto 28

    def _exportar_pdf_thread(self, file_path):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        pdf.cell(200, 10, txt="Ejemplo de exportación a PDF", ln=True)
        pdf.output(file_path)
        self.root.after(0, lambda: messagebox.showinfo("Exportar", f"Archivo PDF guardado en:\n{file_path}"))


# ___________________________________________________________________

# punto 29
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
