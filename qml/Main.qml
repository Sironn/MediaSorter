import QtQuick
import QtQuick.Controls
import QtQuick.Window
import "components"
import "theme.js" as Theme

Window {
    id: window
    visible: true
    width: Math.max(1000, backend.windowW)
    height: Math.max(680, backend.windowH)
    minimumWidth: 1000
    minimumHeight: 680
    x: backend.windowX >= 0 ? backend.windowX : Math.round((Screen.width - width) / 2)
    y: backend.windowY >= 0 ? backend.windowY : Math.round((Screen.height - height) / 2)
    title: backend.page === "workspace" && backend.currentInfo.name
           ? "MediaSorter — " + backend.currentInfo.name : "MediaSorter"
    color: Theme.paper

    Component.onCompleted: {
        if (backend.windowMaximized) showMaximized()
    }

    onClosing: {
        backend.saveWindow(x, y, width, height, visibility === Window.Maximized)
    }

    Connections {
        target: backend
        function onNotify(kind, message) { toast.show(kind, message) }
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

    Toast {
        id: toast
        anchors.horizontalCenter: parent.horizontalCenter
        y: 68
        z: 700
    }

    // Drag-anywhere veil
    Rectangle {
        anchors.fill: parent
        z: 800
        visible: dropArea.containsDrag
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
        onEntered: (drag) => { drag.acceptProposedAction() }
        onDropped: (drop) => {
            if (drop.hasUrls) {
                drop.acceptProposedAction()
                backend.handleDrop(drop.urls)
            }
        }
    }
}
