import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Effects
import "components"
import "theme.js" as Theme

Item {
    id: root
    anchors.fill: parent

    readonly property int handled: backend.movedCount + backend.deletedCount + backend.removedCount
    readonly property string countText: (handled < 10 ? "0" + handled : "" + handled)

    FileDialog {
        id: fileDialog
        title: "选择下一批照片或视频"
        fileMode: FileDialog.OpenFiles
        nameFilters: [backend.mediaFilter, "所有文件 (*)"]
        onAccepted: backend.handleDrop(selectedFiles)
    }

    Shortcut {
        sequences: [StandardKey.Undo]
        enabled: root.visible && backend.canUndo
        onActivated: backend.undoLastMove()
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
        objectName: "finishedSettingsButton"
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

    RowLayout {
        anchors.fill: parent
        anchors.topMargin: 88
        anchors.bottomMargin: 48
        anchors.leftMargin: 56
        anchors.rightMargin: 56
        spacing: 40

        ColumnLayout {
            Layout.alignment: Qt.AlignVCenter
            Layout.preferredWidth: Math.min(470, root.width * 0.42)
            Layout.maximumWidth: 490
            spacing: 0

            Text {
                text: "这一批，\n归位了。"
                color: Theme.ink
                font.pixelSize: root.width < 1120 ? 54 : 64
                font.weight: Font.Bold
                lineHeight: 1.14
            }

            Item { Layout.preferredHeight: 24; Layout.preferredWidth: 1 }

            Text {
                text: "拖入文件，继续下一批。"
                color: Theme.inkSoft
                font.pixelSize: 18
                font.letterSpacing: 0.3
            }

            Item { Layout.preferredHeight: 30; Layout.preferredWidth: 1 }

            Row {
                spacing: 10

                AppButton {
                    text: "继续整理"
                    iconName: "plus"
                    variant: "primary"
                    strong: true
                    implicitHeight: 46
                    horizPad: 22
                    fontPx: 14
                    iconSize: 17
                    tip: "选择文件继续整理（文件夹可直接拖入）"
                    onClicked: fileDialog.open()
                }
                AppButton {
                    objectName: "finishedUndoButton"
                    visible: backend.canUndo
                    text: "撤销"
                    iconName: "undo"
                    variant: "ghost"
                    implicitHeight: 46
                    horizPad: 14
                    fontPx: 14
                    iconSize: 16
                    tip: "撤销上一步操作"
                    tipKey: backend.undoKeyLabel
                    onClicked: backend.undoLastMove()
                }
                AppButton {
                    text: "回到开始页"
                    iconName: "restart"
                    variant: "secondary"
                    implicitHeight: 46
                    horizPad: 18
                    fontPx: 14
                    iconSize: 16
                    tip: "清空当前会话，回到开始页"
                    onClicked: backend.resetToWelcome()
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            RectangularShadow {
                anchors.fill: receipt
                radius: receipt.radius
                blur: 34
                spread: 1
                offset.y: 14
                color: "#24212D33"
            }

            Rectangle {
                id: receipt
                anchors.centerIn: parent
                width: Math.min(parent.width, 360)
                height: Math.min(parent.height, 392)
                radius: 6
                color: Theme.surfaceHigh
                border.color: Theme.line
                border.width: 1
                rotation: -1.2

                Text {
                    x: 26
                    y: 24
                    text: "MediaSorter · 批次回执"
                    color: Theme.inkFaint
                    font.family: backend.monoFamily
                    font.pixelSize: 10
                    font.letterSpacing: 1
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 26
                    y: 24
                    text: "NO. " + root.countText
                    color: Theme.inkFaint
                    font.family: backend.monoFamily
                    font.pixelSize: 10
                }
                Rectangle {
                    x: 26
                    y: 54
                    width: parent.width - 52
                    height: 1
                    color: Theme.line
                }

                Column {
                    x: 26
                    y: 78
                    width: parent.width - 52
                    spacing: 12

                    Item {
                        width: parent.width
                        height: 32
                        Text {
                            text: "已移动"
                            color: Theme.inkSoft
                            font.pixelSize: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            text: "" + backend.movedCount
                            color: Theme.ink
                            font.family: backend.monoFamily
                            font.pixelSize: 26
                            font.weight: Font.DemiBold
                        }
                    }

                    Item {
                        width: parent.width
                        height: 24
                        Text {
                            text: "移到" + backend.trashName
                            color: Theme.inkSoft
                            font.pixelSize: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            text: "" + backend.deletedCount
                            color: Theme.ink
                            font.family: backend.monoFamily
                            font.pixelSize: 17
                            font.weight: Font.DemiBold
                        }
                    }

                    Item {
                        width: parent.width
                        height: 24
                        visible: backend.removedCount > 0
                        Text {
                            text: "从列表移除"
                            color: Theme.inkSoft
                            font.pixelSize: 14
                            anchors.verticalCenter: parent.verticalCenter
                        }
                        Text {
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            text: "" + backend.removedCount
                            color: Theme.ink
                            font.family: backend.monoFamily
                            font.pixelSize: 17
                            font.weight: Font.DemiBold
                        }
                    }
                }

                Item {
                    x: parent.width - 206
                    y: parent.height - 128
                    width: 190
                    height: 88
                    rotation: -7
                    Rectangle {
                        anchors.fill: parent
                        radius: 5
                        color: Theme.surfaceHigh
                        border.color: Theme.cobalt
                        border.width: 2.2
                    }
                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 5
                        radius: 2
                        color: "transparent"
                        border.color: Theme.cobalt
                        border.width: 1
                    }
                    Column {
                        anchors.centerIn: parent
                        spacing: 2
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: "已归位"
                            color: Theme.cobalt
                            font.pixelSize: 30
                            font.weight: Font.Bold
                            font.letterSpacing: 4
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: "这一批 · 收好了"
                            color: Theme.cobalt
                            font.pixelSize: 10
                            font.letterSpacing: 1.6
                        }
                    }
                }
            }
        }
    }
}
