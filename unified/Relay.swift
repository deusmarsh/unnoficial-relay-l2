import UniformTypeIdentifiers
import AppKit

@main
final class RelayApp: NSObject, NSApplicationDelegate {
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 560, height: 400),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    let status = NSTextField(wrappingLabelWithString: "")
    let button = NSButton(title: "Open 4game", target: nil, action: nil)

    let progress = NSProgressIndicator()
    let details = NSTextView()
    let installerButton = NSButton(title: "Choose Installer…", target: nil, action: nil)
    let websiteButton = NSButton(title: "4game Website", target: nil, action: nil)
    let copyButton = NSButton(title: "Copy Error", target: nil, action: nil)
    let logButton = NSButton(title: "Show Log", target: nil, action: nil)
    private var logURL: URL?

    static func main() {
        let app = NSApplication.shared
        let delegate = RelayApp()
        app.delegate = delegate
        app.setActivationPolicy(.regular)
        withExtendedLifetime(delegate) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        window.title = "Relay · Lineage 2 Legacy"
        let intro = NSTextField(wrappingLabelWithString: "Relay prepares Wine on first use and opens the official 4game launcher. Sign in to 4game and select Lineage 2 Legacy.")
        button.target = self
        button.action = #selector(start)
        let dock = NSButton(title: "How to Keep Relay in the Dock", target: self, action: #selector(dockHelp))
        copyButton.target = self
        copyButton.action = #selector(copyError)
        copyButton.isHidden = true
        logButton.target = self
        logButton.action = #selector(showLog)
        logButton.isHidden = true
        status.isSelectable = true
        progress.style = .spinning
        progress.controlSize = .small
        progress.isDisplayedWhenStopped = false
        let actions = NSStackView(views: [button, progress, logButton, copyButton])
        installerButton.target = self
        installerButton.action = #selector(chooseInstaller)
        websiteButton.target = self
        websiteButton.action = #selector(openWebsite)
        let recovery = NSStackView(views: [installerButton, websiteButton])
        installerButton.isHidden = true
        websiteButton.isHidden = true
        let stack = NSStackView(views: [intro, dock, actions, status, recovery])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 12
        let content = window.contentView!
        content.addSubview(stack)
        stack.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo: content.leadingAnchor, constant: 20),
                                     stack.trailingAnchor.constraint(equalTo: content.trailingAnchor, constant: -20),
                                     stack.topAnchor.constraint(equalTo: content.topAnchor, constant: 20)])
        window.contentMinSize = NSSize(width: 480, height: 320)
        let scroll = NSScrollView()
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        details.isEditable = false
        details.isSelectable = true
        details.isRichText = false
        details.isVerticallyResizable = true
        details.autoresizingMask = [.width]
        details.textContainer?.widthTracksTextView = true
        details.font = .monospacedSystemFont(ofSize: 12, weight: .regular)
        scroll.documentView = details
        scroll.translatesAutoresizingMaskIntoConstraints = false
        content.addSubview(scroll)
        NSLayoutConstraint.activate([
            intro.widthAnchor.constraint(equalTo: stack.widthAnchor),
            status.widthAnchor.constraint(equalTo: stack.widthAnchor),
            scroll.topAnchor.constraint(equalTo: stack.bottomAnchor, constant: 8),
            scroll.leadingAnchor.constraint(equalTo: stack.leadingAnchor),
            scroll.trailingAnchor.constraint(equalTo: stack.trailingAnchor),
            scroll.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -20)
        ])
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    @objc private func dockHelp() {
        let alert = NSAlert()
        alert.messageText = "Keep Relay in the Dock"
        alert.informativeText = "Right-click Relay in the Dock and choose Options → Keep in Dock."
        alert.runModal()
    }

    @objc private func copyError() {
        let text = [status.stringValue, details.string].filter { !$0.isEmpty }.joined(separator: "\n")
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(text, forType: .string)
    }

    @objc private func showLog() {
        if let logURL { NSWorkspace.shared.activateFileViewerSelecting([logURL]) }
    }

    @objc private func start() { launch(installer: nil) }

    @objc private func openWebsite() {
        NSWorkspace.shared.open(URL(string: "https://ru.4game.ru/")!)
    }

    @objc private func chooseInstaller() {
        let panel = NSOpenPanel()
        panel.title = "Choose the official 4game Windows installer"
        panel.allowedContentTypes = [UTType(filenameExtension: "exe")!]
        panel.canChooseDirectories = false
        panel.beginSheetModal(for: window) { result in
            if result == .OK, let file = panel.url { self.launch(installer: file) }
        }
    }

    private func launch(installer: URL?) {
        installerButton.isHidden = true
        websiteButton.isHidden = true
        details.string = ""
        copyButton.isHidden = true
        logButton.isHidden = true
        logURL = nil
        guard let script = Bundle.main.url(forResource: "prepare", withExtension: "sh") else {
            self.status.stringValue = "Relay is missing its setup script."; return
        }
        do {
            let task = Process()
            task.executableURL = URL(fileURLWithPath: "/bin/bash")
            task.arguments = [script.path] + (installer.map { [$0.path] } ?? [])
            let fm = FileManager.default
            let support = try fm.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
            let directory = support.appendingPathComponent("Relay Legacy RU/Logs", isDirectory: true)
            try fm.createDirectory(at: directory, withIntermediateDirectories: true)
            let url = directory.appendingPathComponent("relay-\(UUID().uuidString).log")
            guard fm.createFile(atPath: url.path, contents: nil, attributes: [.posixPermissions: 0o600]) else {
                throw CocoaError(.fileWriteUnknown)
            }
            let log = try FileHandle(forWritingTo: url)
            defer { try? log.close() }
            logURL = url
            logButton.isHidden = false
            task.standardOutput = log
            task.standardError = log
            button.isEnabled = false
            self.status.stringValue = "Preparing Wine and opening 4game…"
            try task.run()
            progress.startAnimation(nil)
            DispatchQueue.global().async {
                task.waitUntilExit()
                let failed = task.terminationStatus != 0
                let detail: String
                if failed {
                    do { detail = String(decoding: try Data(contentsOf: url), as: UTF8.self) }
                    catch { detail = error.localizedDescription }
                } else {
                    detail = ""
                }
                DispatchQueue.main.async {
                    self.progress.stopAnimation(nil)
                    self.button.isEnabled = true
                    self.status.stringValue = failed ? "Could not open 4game. Exit code: \(task.terminationStatus)." : "4game is ready. To play in a window, choose windowed mode in the game settings."
                    if task.terminationStatus == 42 {
                        self.status.stringValue = "Download the official Windows installer from the 4game website, then choose the downloaded file."
                        self.installerButton.isHidden = false
                        self.websiteButton.isHidden = false
                    }
                    self.details.string = detail
                    self.details.scrollToBeginningOfDocument(nil)
                    self.copyButton.isHidden = !failed
                }
            }
        } catch {
            button.isEnabled = true
            status.stringValue = error.localizedDescription
            copyButton.isHidden = false
        }
    }
}
