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
    property string iconName: "trash"
    property bool danger: true
    property bool showDontAskAgain: false
    property bool dontAskAgain: false
    property bool accepted: false

    signal confirmed()
    signal cancelled()

    modal: true
    focus: true
    width: 430
    padding: 0
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    x: Math.round((parent.width - width) / 2)
    y: Math.round((parent.height - height) / 2)

    function openConfirm(fileNameValue) {
        fileName = fileNameValue || ""
        dontAskAgain = false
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
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.topMargin: 22
            Layout.bottomMargin: 16
            spacing: 0

            RowLayout {
                spacing: 10
                Rectangle {
                    width: 30
                    height: 30
                    radius: 6
                    color: root.danger ? Theme.dangerSoft : Theme.cobaltSoft
                    Icon {
                        anchors.centerIn: parent
                        name: root.iconName
                        size: 17
                        color: root.danger ? Theme.danger : Theme.cobalt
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
                Layout.topMargin: 8
                text: root.bodyText
                color: Theme.inkSoft
                font.pixelSize: 13
                lineHeight: 1.55
                wrapMode: Text.Wrap
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.topMargin: 12
                visible: root.fileName !== ""
                Layout.preferredHeight: visible ? 34 : 0
                implicitHeight: Layout.preferredHeight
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

            Item {
                objectName: "dontAskAgainRow"
                Layout.fillWidth: true
                Layout.topMargin: 16
                visible: root.showDontAskAgain
                Layout.preferredHeight: visible ? 24 : 0
                implicitHeight: Layout.preferredHeight

                Rectangle {
                    id: checkBox
                    x: 0
                    anchors.verticalCenter: parent.verticalCenter
                    width: 16
                    height: 16
                    radius: 3
                    color: root.dontAskAgain ? Theme.cobalt : Theme.surfaceHigh
                    border.width: 1
                    border.color: root.dontAskAgain ? Theme.cobalt : Theme.lineStrong
                    Icon {
                        anchors.centerIn: parent
                        visible: root.dontAskAgain
                        name: "check"
                        size: 11
                        color: Theme.cream
                        weight: 2.2
                    }
                }
                Text {
                    anchors.left: checkBox.right
                    anchors.leftMargin: 8
                    anchors.verticalCenter: parent.verticalCenter
                    text: "删除时不再提示"
                    color: Theme.inkSoft
                    font.pixelSize: 12
                }
                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.dontAskAgain = !root.dontAskAgain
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
            Layout.leftMargin: 20
            Layout.rightMargin: 20
            Layout.topMargin: 14
            Layout.bottomMargin: 14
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
                onClicked: root.confirmAction()
            }
        }
    }
}
