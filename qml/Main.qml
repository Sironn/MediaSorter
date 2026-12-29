import QtQuick
import QtQuick.Controls
import QtQuick.Window
import "components"
import "theme.js" as Theme

Window {
    id: window
    visible: true
    width: backend.windowW
    height: backend.windowH
    minimumWidth: backend.windowMinW
    minimumHeight: backend.windowMinH
    x: backend.windowX
    y: backend.windowY
    title: backend.page === "workspace" && backend.currentInfo.name
           ? "MediaSorter — " + backend.currentInfo.name : "MediaSorter"
    color: Theme.paper

    property bool dragging: false
    property bool dragSingleFolder: false
    property rect normalGeometry: Qt.rect(backend.windowX, backend.windowY, backend.windowW, backend.windowH)

    function rememberNormalGeometry() {
        if (visibility !== Window.Maximized && visibility !== Window.FullScreen)
            normalGeometry = Qt.rect(x, y, width, height)
    }

    onXChanged: rememberNormalGeometry()
    onYChanged: rememberNormalGeometry()
    onWidthChanged: rememberNormalGeometry()
    onHeightChanged: rememberNormalGeometry()

    Component.onCompleted: {
        if (backend.windowMaximized) showMaximized()
        if (backend.startupNotice !== "") {
            Qt.callLater(function() {
                restoreToast.show(backend.startupNoticeKind, backend.startupNotice)
            })
        }
    }

    onClosing: {
        var maximized = visibility === Window.Maximized
        var r = maximized ? normalGeometry : Qt.rect(x, y, width, height)
        backend.saveWindow(r.x, r.y, r.width, r.height, maximized)
        backend.flushProgress()
    }

    function resetDrag() {
        dragging = false
        dragSingleFolder = false
        workspace.updateDrag(false, 0, 0, false)
    }

    function dragTargetAt(dropX, dropY, singleFolder) {
        if (backend.page === "welcome" || backend.page === "finished")
            return { "zone": "list", "slot": -1 }
        if (backend.page === "workspace") {
            var p = workspace.mapFromItem(dropArea, dropX, dropY)
            return workspace.hitTestDrop(p.x, p.y, singleFolder)
        }
        return { "zone": "", "slot": -1 }
    }

    function applyDrag(drag, dropX, dropY, recomputeFolder) {
        var page = backend.page
        if (page !== "welcome" && page !== "finished" && page !== "workspace") {
            resetDrag()
            drag.accepted = false
            return
        }
        if (recomputeFolder)
            dragSingleFolder = backend.isSingleFolderDrop(drag.urls)
        dragging = true
        if (page === "workspace") {
            var p = workspace.mapFromItem(dropArea, dropX, dropY)
            workspace.updateDrag(true, p.x, p.y, dragSingleFolder)
        } else {
            workspace.updateDrag(false, 0, 0, false)
        }
        // Keep the drag session alive over the whole window; invalid zones are
        // rejected on drop instead of refusing move events mid-drag.
        drag.acceptProposedAction()
    }

    function handleDropEvent(drop) {
        if (!drop.hasUrls) {
            drop.accepted = false
            return
        }
        var single = backend.isSingleFolderDrop(drop.urls)
        var target = dragTargetAt(drop.x, drop.y, single)
        if (target.zone === "slot") {
            drop.acceptProposedAction()
            backend.setSlotFolder(target.slot, drop.urls[0])
        } else if (target.zone === "stage" || target.zone === "list") {
            drop.acceptProposedAction()
            backend.handleDrop(drop.urls)
        } else {
            drop.accepted = false
        }
    }

    Connections {
        target: backend
        function onNotify(kind, message) { toast.show(kind, message) }
        function onPageChanged() { window.resetDrag() }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.paper
    }

    WelcomeView {
        objectName: "welcomePage"
        anchors.fill: parent
        visible: backend.page === "welcome"
    }
    WorkspaceView {
        id: workspace
        objectName: "workspacePage"
        anchors.fill: parent
        visible: backend.page === "workspace"
    }
    FinishedView {
        objectName: "finishedPage"
        anchors.fill: parent
        visible: backend.page === "finished"
    }
    SettingsView {
        objectName: "settingsPage"
        anchors.fill: parent
        visible: backend.page === "settings"
    }

    Toast {
        id: toast
        objectName: "toast"
        anchors.horizontalCenter: parent.horizontalCenter
        y: 14
        z: 700
    }

    Toast {
        id: restoreToast
        objectName: "restoreToast"
        anchors.horizontalCenter: parent.horizontalCenter
        y: 14
        z: 720
        duration: 4600
    }

    // Drag-anywhere veil (welcome / finished only; workspace owns its own zones)
    Rectangle {
        anchors.fill: parent
        z: 800
        visible: dragging && (backend.page === "welcome" || backend.page === "finished")
        color: Qt.rgba(0.91, 0.93, 0.91, 0.90)

        Rectangle {
            anchors.fill: parent
            anchors.margins: 20
            radius: 12
            color: "transparent"
            border.width: 2
            border.color: Theme.cobalt
        }
        Column {
            anchors.centerIn: parent
            spacing: 12
            Icon { anchors.horizontalCenter: parent.horizontalCenter; name: "arrowDown"; size: 36; color: Theme.cobalt; weight: 1.7 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "松手，放下这些影像"; color: Theme.ink; font.pixelSize: 34; font.weight: Font.Bold }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "单个 / 多个文件，或整个文件夹"; color: Theme.inkSoft; font.pixelSize: 14 }
        }
    }

    DropArea {
        id: dropArea
        anchors.fill: parent
        z: 900
        keys: ["text/uri-list"]
        onEntered: (drag) => {
            if (!drag.hasUrls) {
                drag.accepted = false
                return
            }
            applyDrag(drag, drag.x, drag.y, true)
        }
        onPositionChanged: (drag) => {
            if (!drag.hasUrls) return
            applyDrag(drag, drag.x, drag.y, false)
        }
        onExited: resetDrag()
        onDropped: (drop) => {
            try {
                handleDropEvent(drop)
            } finally {
                resetDrag()
            }
        }
    }
}
