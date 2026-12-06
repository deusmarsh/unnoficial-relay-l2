import AppKit

@main
final class RelayApp: NSObject, NSApplicationDelegate {
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 480, height: 290),
                          styleMask: [.titled, .closable, .miniaturizable], backing: .buffered, defer: false)
    let shortcut = NSButton(checkboxWithTitle: "Создать ярлык Relay на рабочем столе", target: nil, action: nil)
    let status = NSTextField(wrappingLabelWithString: "")
    let button = NSButton(title: "Открыть 4game", target: nil, action: nil)

    static func main() {
        let app = NSApplication.shared
        let delegate = RelayApp()
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        window.title = "Relay · Lineage 2 Legacy"
        let intro = NSTextField(wrappingLabelWithString: "Relay загрузит Wine и запустит официальный 4game. Войдите в 4game и выберите Lineage 2 Legacy.")
        button.target = self
        button.action = #selector(start)
        let dock = NSButton(title: "Как закрепить Relay в Dock", target: self, action: #selector(dockHelp))
        let stack = NSStackView(views: [intro, shortcut, dock, button, status])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 12
        let content = window.contentView!
        content.addSubview(stack)
        stack.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 20),
                                     stack.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -20),
                                     stack.topAnchor.constraint(equalTo: content.topAnchor, constant: 20)])
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    @objc private func dockHelp() {
        let alert = NSAlert()
        alert.messageText = "Оставить Relay в Dock"
        alert.informativeText = "Нажмите правой кнопкой мыши на Relay в Dock и выберите «Параметры» → «Оставить в Dock»."
        alert.runModal()
    }

    @objc private func start() {
        guard let script = Bundle.main.url(forResource: "prepare", withExtension: "sh") else {
            self.status.stringValue = "В приложении отсутствует prepare.sh."; return
        }
        do {
            if shortcut.state == .on {
                let fm = FileManager.default
                let desktop = try fm.url(for: .desktopDirectory, in: .userDomainMask, appropriateFor: nil, create: false)
                let alias = desktop.appendingPathComponent("Relay Legacy")
                if (try? URL(resolvingAliasFileAt: alias).standardizedFileURL) != Bundle.main.bundleURL.standardizedFileURL {
                    let data = try Bundle.main.bundleURL.bookmarkData(options: .suitableForBookmarkFile, includingResourceValuesForKeys: nil, relativeTo: nil)
                    guard !fm.fileExists(atPath: alias.path) else {
                        self.status.stringValue = "Имя ярлыка занято. Снимите галочку или переименуйте существующий файл."; return
                    }
                    try URL.writeBookmarkData(data, to: alias)
                }
            }
            let task = Process()
            task.executableURL = URL(fileURLWithPath: "/bin/bash")
            task.arguments = [script.path]
            let log = Pipe()
            task.standardError = log
            button.isEnabled = false
            self.status.stringValue = "Подготовка Wine и запуск 4game…"
            try task.run()
            DispatchQueue.global().async {
                let data = log.fileHandleForReading.readDataToEndOfFile()
                task.waitUntilExit()
                let detail = String(decoding: data.suffix(1200), as: UTF8.self)
                DispatchQueue.main.async {
                    self.button.isEnabled = true
                    self.status.stringValue = task.terminationStatus == 0 ? "Процесс 4game завершён." : "Не удалось запустить 4game. " + detail
                }
            }
        } catch { self.button.isEnabled = true; self.status.stringValue = error.localizedDescription }
    }
}
