import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Effects
import "components"
import "theme.js" as Theme

Item {
    id: root
    objectName: "settingsPage"
    anchors.fill: parent

    Shortcut {
        sequence: "Esc"
        enabled: root.visible
        onActivated: backend.closeSettings()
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
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.topMargin: 25
        anchors.rightMargin: 40
        text: "返回"
        iconName: "previous"
        variant: "ghost"
        iconSize: 14
        horizPad: 10
        implicitHeight: 34
        fontPx: 12
        tip: "返回上一页"
        tipKey: "Esc"
        tipBelow: true
        onClicked: backend.closeSettings()
    }

    RectangularShadow {
        anchors.fill: board
        radius: board.radius
        blur: 34
        spread: 1
        offset.y: 12
        color: "#24212D33"
    }

    Rectangle {
        id: board
        objectName: "settingsBoard"
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        width: Math.min(860, root.width - 88)
        height: settingsContent.implicitHeight + 54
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
            id: settingsContent
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.leftMargin: 46
            anchors.rightMargin: 46
            anchors.topMargin: 36
            spacing: 0

            Text {
                text: "设置"
                color: Theme.ink
                font.pixelSize: 32
                font.weight: Font.Bold
            }

            Item { Layout.preferredHeight: 18; Layout.preferredWidth: 1 }

            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line }

            // 1. Remember progress
            RowLayout {
                objectName: "settingRememberProgress"
                Layout.fillWidth: true
                Layout.preferredHeight: 86
                spacing: 24

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    spacing: 5
                    Text {
                        text: "记住进度"
                        color: Theme.ink
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    Text {
                        Layout.fillWidth: true
                        text: "下次打开直接继续未整理完的这一批，处理完后自动清除记录。"
                        color: Theme.inkSoft
                        font.pixelSize: 12
                        wrapMode: Text.Wrap
                        lineHeight: 1.35
                    }
                }
                ToggleSwitch {
                    objectName: "rememberProgressToggle"
                    checked: backend.rememberProgress
                    Layout.alignment: Qt.AlignVCenter
                    onToggled: (next) => backend.setRememberProgress(next)
                }
            }

            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line }

            // 2. Drop merge mode
            RowLayout {
                objectName: "settingDropMode"
                Layout.fillWidth: true
                Layout.preferredHeight: 112
                spacing: 24

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    spacing: 4
                    Text {
                        text: "拖入方式"
                        color: Theme.ink
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    Text {
                        Layout.fillWidth: true
                        text: "已有一批待整理内容时，新拖入的文件如何处理。"
                        color: Theme.inkSoft
                        font.pixelSize: 12
                        wrapMode: Text.Wrap
                    }
                    Text {
                        Layout.fillWidth: true
                        Layout.topMargin: 2
                        text: "追加：保留当前列表，新文件排在末尾。替换：清空当前列表，以新文件重新开始。"
                        color: Theme.inkSoft
                        font.pixelSize: 11
                        wrapMode: Text.Wrap
                        lineHeight: 1.35
                    }
                }
                SegmentedChoice {
                    objectName: "dropModeControl"
                    Layout.alignment: Qt.AlignVCenter
                    implicitWidth: 256
                    options: [
                        { value: "append", label: "追加到当前列表" },
                        { value: "replace", label: "替换当前列表" }
                    ]
                    value: backend.dropMode
                    onChosen: (nextValue) => backend.setDropMode(nextValue)
                }
            }

            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.line }

            // 3. Delete confirmation
            RowLayout {
                objectName: "settingConfirmDelete"
                Layout.fillWidth: true
                Layout.preferredHeight: 88
                spacing: 24

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    spacing: 5
                    Text {
                        text: "删除前二次确认"
                        color: Theme.ink
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    Text {
                        Layout.fillWidth: true
                        text: "关闭后，删除会直接移到" + backend.trashName + "；删除弹窗里勾选“不再提示”也会关闭此项。"
                        color: Theme.inkSoft
                        font.pixelSize: 12
                        wrapMode: Text.Wrap
                        lineHeight: 1.35
                    }
                }
                ToggleSwitch {
                    objectName: "confirmDeleteToggle"
                    checked: backend.confirmDelete
                    Layout.alignment: Qt.AlignVCenter
                    onToggled: (next) => backend.setConfirmDelete(next)
                }
            }
        }
    }
}
