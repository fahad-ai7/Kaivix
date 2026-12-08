# Kaivix Desktop

Kaivix brings the most useful commands from the original Windows terminal assistant into a desktop window. Search for a command, pin shortcuts, or capture the primary screen and preview it in the app.

## Run on Windows

From the repository folder in PowerShell:

```powershell
python -m pip install -r requirements.txt
python src/gui.py
```

Press **Ctrl+K** to focus command search. Press **Enter** to run the selected command. For Google or YouTube, enter your search terms in the field below the command list. Use **Pin** or **Unpin** to change your shortcuts. Kaivix remembers your pins between launches.

**Take screenshot** briefly hides Kaivix, captures the primary screen, and saves a PNG in the **Kaivix** folder under **Pictures**. The preview includes an **Open screenshot folder** button.

The original terminal interface is also available with `python src/main.py`.
