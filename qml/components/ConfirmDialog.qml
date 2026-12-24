import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme.js" as Theme

Popup {
    id: root

    property string fileName: ""
    property string titleText: "删除这个文件？"
    property string bodyText: ""
    property string confirmText: "删除"
    property bool danger: true
    property bool accepted: false

    signal confirmed()
    signal cancelled()

    modal: true
    focus: true
    width: 430
    padding: 0
    closePolicy: Popup.CloseOnEscape
    x: Math.round((parent.width - width) / 2)
    y: Math.round((parent.height - height) / 2)

    function openConfirm(fileNameValue) {
        fileName = fileNameValue || ""
        accepted = false
        open()
    }

    function confirmAction() {
        if (!root.opened) return
        root.accepted = true
        root.confirmed()
        root.close()
    }

    Shortcut {
        sequences: ["Return", "Enter"]
        enabled: root.opened
        onActivated: root.confirmAction()
    }

    onClosed: {
        if (!accepted) root.cancelled()
    }

    Overlay.modal: Rectangle {
        color: Qt.rgba(0.03, 0.05, 0.06, 0.52)
    }

    background: Rectangle {
        color: Theme.surfaceHigh
        radius: 10
        border.width: 1
        border.color: Theme.lineStrong
    }

    contentItem: ColumnLayout {
        spacing: 0
        anchors.fill: parent

        ColumnLayout {
            Layout.fillWidth: true
            Layout.margins: 26
            Layout.bottomMargin: 20
            spacing: 8

            RowLayout {
                spacing: 10
                Rectangle {
                    width: 30
                    height: 30
                    radius: 6
                    color: Theme.dangerSoft
                    Icon {
                        anchors.centerIn: parent
                        name: "trash"
                        size: 17
                        color: Theme.danger
                        weight: 1.8
                    }
                }
                Text {
                    text: root.titleText
                    color: Theme.ink
                    font.pixelSize: 19
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
            }

            Text {
                Layout.fillWidth: true
                Layout.topMargin: 5
                text: root.bodyText
                color: Theme.inkSoft
                font.pixelSize: 13
                lineHeight: 1.55
                wrapMode: Text.Wrap
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: 4
                height: 34
                radius: 4
                color: Theme.paper
                Text {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    verticalAlignment: Text.AlignVCenter
                    text: root.fileName
                    color: Theme.inkSoft
                    font.family: backend.monoFamily
                    font.pixelSize: 11
                    elide: Text.ElideMiddle
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: Theme.line
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 20
            spacing: 8

            Text {
                text: "Esc 取消 · Enter 确认"
                color: Theme.inkFaint
                font.family: backend.monoFamily
                font.pixelSize: 10
                Layout.fillWidth: true
            }

            AppButton {
                text: "取消"
                variant: "secondary"
                horizPad: 18
                onClicked: {
                    root.accepted = false
                    root.close()
                }
            }

            AppButton {
                text: root.confirmText
                iconName: "trash"
                variant: root.danger ? "danger" : "primary"
                horizPad: 16
                strong: true
                tip: "移入" + backend.trashName + "（默认）"
                tipKey: "Enter"
                onClicked: root.confirmAction()
            }
        }
    }
}
