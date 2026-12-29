import QtQuick
import QtQuick.Controls
import "../theme.js" as Theme

Popup {
    id: root
    objectName: "mediaMenu"

    property string targetPath: ""
    property string labelText: "打开所在文件夹"

    signal revealRequested(string path)

    width: 208
    height: 44
    padding: 6
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    function openFor(path, px, py, boundsWidth, boundsHeight) {
        targetPath = path || ""
        if (!targetPath) return
        x = Math.max(8, Math.min(Math.round(px), Math.max(8, boundsWidth - width - 8)))
        y = Math.max(8, Math.min(Math.round(py), Math.max(8, boundsHeight - height - 8)))
        open()
    }

    background: Rectangle {
        color: Theme.surfaceHigh
        radius: 8
        border.width: 1
        border.color: Theme.lineStrong
    }

    contentItem: Item {
        Rectangle {
            anchors.fill: parent
            radius: 4
            color: actionArea.containsMouse ? Theme.paper : "transparent"

            Row {
                x: 9
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                Icon {
                    name: "folder"
                    size: 14
                    color: Theme.inkSoft
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    text: root.labelText
                    color: Theme.ink
                    font.pixelSize: 12
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            MouseArea {
                id: actionArea
                objectName: "mediaMenuRevealAction"
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    var target = root.targetPath
                    root.close()
                    if (target) root.revealRequested(target)
                }
            }
        }
    }
}
