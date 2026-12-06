import SwiftUI
import AppKit

@main
struct RelayApp: App {
    var body: some Scene {
        Window("Relay Legacy", id: "installer") { InstallerView() }
            .windowResizability(.contentSize)
    }
}

struct InstallerView: View {
    @State private var shortcut = false
    @State private var dock = false
    @State private var busy = false
    @State private var message = ""
    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Lineage 2 Legacy").font(.title)
            Text("Relay загрузит Wine и запустит официальный 4game. Для установки игры войдите в 4game и выберите Legacy.")
            Toggle("Создать ярлык Relay на рабочем столе", isOn: $shortcut)
            Toggle("Показать, как закрепить Relay в Dock", isOn: $dock)
            if dock { Text("Нажмите правой кнопкой на Relay в Dock → Параметры → Оставить в Dock.") }
            Button(busy ? "Выполняется…" : "Открыть 4game", action: start).disabled(busy)
            Text(message).textSelection(.enabled)
        }.padding(24).frame(width: 470)
    }

    private func start() {
        guard let script = Bundle.main.url(forResource: "prepare", withExtension: "sh") else {
            message = "В приложении отсутствует prepare.sh."; return
        }
        do {
            if shortcut {
                let fm = FileManager.default
                let desktop = try fm.url(for: .desktopDirectory, in: .userDomainMask, appropriateFor: nil, create: false)
                let alias = desktop.appendingPathComponent("Relay Legacy")
                if (try? URL(resolvingAliasFileAt: alias).standardizedFileURL) != Bundle.main.bundleURL.standardizedFileURL {
                    let data = try Bundle.main.bundleURL.bookmarkData(options: .suitableForBookmarkFile, includingResourceValuesForKeys: nil, relativeTo: nil)
                    guard !fm.fileExists(atPath: alias.path) else {
                        message = "Имя ярлыка занято. Снимите галочку или переименуйте существующий файл."; return
                    }
                    try URL.writeBookmarkData(data, to: alias)
                }
            }
            let task = Process()
            task.executableURL = URL(fileURLWithPath: "/bin/bash")
            task.arguments = [script.path]
            let log = Pipe()
            task.standardError = log
            busy = true
            message = "Подготовка Wine и запуск 4game…"
            try task.run()
            DispatchQueue.global().async {
                let data = log.fileHandleForReading.readDataToEndOfFile()
                task.waitUntilExit()
                let detail = String(decoding: data.suffix(1200), as: UTF8.self)
                DispatchQueue.main.async {
                    busy = false
                    message = task.terminationStatus == 0 ? "Процесс 4game завершён." : "Не удалось запустить 4game. " + detail
                }
            }
        } catch { busy = false; message = error.localizedDescription }
    }
}
