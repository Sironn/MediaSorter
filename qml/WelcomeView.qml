import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Effects
import "components"
import "theme.js" as Theme

Item {
    id: root
    anchors.fill: parent

    function pickFiles() {
        if (!backend.scanning) fileDialog.open()
    }

    function pickFolder() {
        if (!backend.scanning) folderDialog.open()
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.paper
    }

    Row {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 29
        anchors.leftMargin: 44
        spacing: 9
        BrandMark { size: 24; anchors.verticalCenter: parent.verticalCenter }
        Text {
            text: "MediaSorter"
            color: Theme.ink
            font.pixelSize: 18
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    AppButton {
        objectName: "welcomeSettingsButton"
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.topMargin: 25
        anchors.rightMargin: 40
        text: ""
        iconName: "settings"
        variant: "ghost"
        iconSize: 16
        horizPad: 10
        implicitHeight: 34
        radius: 6
        tip: "设置"
        tipBelow: true
        onClicked: backend.openSettings()
    }

    RectangularShadow {
        anchors.fill: panel
        radius: panel.radius
        blur: 34
        spread: 1
        offset.y: 12
        color: "#24212D33"
    }

    Rectangle {
        id: panel
        anchors.fill: parent
        anchors.topMargin: 82
        anchors.leftMargin: 36
        anchors.rightMargin: 36
        anchors.bottomMargin: 36
        radius: 12
        color: Theme.surfaceHigh
        border.width: 1
        border.color: Theme.line
        clip: true

        Canvas {
            anchors.fill: parent
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = Theme.cobalt
                ctx.lineWidth = 1.6
                var m = 18
                var L = 12
                ctx.beginPath()
                ctx.moveTo(m, m + L); ctx.lineTo(m, m); ctx.lineTo(m + L, m)
                ctx.moveTo(width - m - L, m); ctx.lineTo(width - m, m); ctx.lineTo(width - m, m + L)
                ctx.moveTo(width - m, height - m - L); ctx.lineTo(width - m, height - m); ctx.lineTo(width - m - L, height - m)
                ctx.moveTo(m + L, height - m); ctx.lineTo(m, height - m); ctx.lineTo(m, height - m - L)
                ctx.stroke()
            }
        }

        ColumnLayout {
            anchors.centerIn: parent
            spacing: 0

            Text {
                Layout.alignment: Qt.AlignHCenter
                // Trailing full-width punctuation (，。) adds blank advance on the
                // right, shifting the visible glyphs left. 42px left margin (net
                // +21px shift once centred) balances the ink optically.
                Layout.leftMargin: 42
                text: "拖入文件，\n开始整理。"
                color: Theme.ink
                font.pixelSize: root.width < 1120 ? 54 : 64
                font.weight: Font.Bold
                lineHeight: 1.14
                horizontalAlignment: Text.AlignHCenter
            }

            Item { Layout.preferredHeight: 16; Layout.preferredWidth: 1 }

            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "照片 · 视频 · 整个文件夹"
                color: Theme.inkSoft
                font.pixelSize: 15
                font.letterSpacing: 0.4
                horizontalAlignment: Text.AlignHCenter
            }

            Item { Layout.preferredHeight: 30; Layout.preferredWidth: 1 }

            Row {
                Layout.alignment: Qt.AlignHCenter
                spacing: 10

                AppButton {
                    text: "选择文件"
                    iconName: "image"
                    variant: "primary"
                    strong: true
                    implicitHeight: 44
                    horizPad: 20
                    fontPx: 14
                    iconSize: 17
                    enabled: !backend.scanning
                    onClicked: root.pickFiles()
                }
                AppButton {
                    text: "选择文件夹"
                    iconName: "folder"
                    variant: "secondary"
                    implicitHeight: 44
                    horizPad: 18
                    fontPx: 14
                    iconSize: 17
                    enabled: !backend.scanning
                    onClicked: root.pickFolder()
                }
            }

            Item {
                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: 2
                Layout.preferredWidth: 480
                Layout.preferredHeight: 48

                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 12
                    spacing: 8
                    visible: backend.scanning

                    Rectangle {
                        width: 8
                        height: 8
                        radius: 4
                        color: Theme.cobalt
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: "正在读取文件…"
                        color: Theme.cobaltDeep
                        font.pixelSize: 12
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                Column {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 8
                    width: parent.width
                    spacing: 4
                    visible: !backend.scanning && backend.pageError !== ""

                    Icon {
                        anchors.horizontalCenter: parent.horizontalCenter
                        name: "warning"
                        size: 15
                        color: Theme.danger
                        weight: 1.8
                    }
                    Text {
                        width: parent.width
                        text: backend.pageError
                        color: Theme.dangerDeep
                        font.pixelSize: 12
                        lineHeight: 1.45
                        wrapMode: Text.Wrap
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        maximumLineCount: 2
                    }
                }
            }
        }
    }

    FileDialog {
        id: fileDialog
        title: "选择照片或视频"
        fileMode: FileDialog.OpenFiles
        nameFilters: [backend.mediaFilter, "所有文件 (*)"]
        onAccepted: backend.handleDrop(selectedFiles)
    }

    FolderDialog {
        id: folderDialog
        title: "选择媒体文件夹"
        onAccepted: backend.handleDrop([selectedFolder])
    }
}
