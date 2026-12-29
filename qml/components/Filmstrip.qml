import QtQuick
import "../theme.js" as Theme

Item {
    id: strip
    objectName: "filmstrip"
    clip: true

    property var covers: ({})
    signal contextMenuRequested(int index, real x, real y)

    function syncCurrent() {
        if (backend.currentIndex >= 0 && backend.currentIndex < list.count) {
            list.positionViewAtIndex(backend.currentIndex, ListView.Center)
        }
    }

    Connections {
        target: backend
        function onCurrentIndexChanged() { Qt.callLater(strip.syncCurrent) }
        function onPlaylistChanged() { Qt.callLater(strip.syncCurrent) }
        function onVideoCoverReady(path, url) {
            var next = {}
            for (var key in strip.covers) next[key] = strip.covers[key]
            next[path] = url
            strip.covers = next
        }
    }

    Component.onCompleted: Qt.callLater(syncCurrent)

    ListView {
        id: list
        objectName: "filmList"
        anchors.fill: parent
        orientation: ListView.Horizontal
        spacing: 8
        // Keep the 4px outer ring outside the frame inside the horizontal clip area.
        leftMargin: 3
        rightMargin: 3
        clip: true
        model: backend.playlist
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.HorizontalFlick

        delegate: Item {
            id: tile

            readonly property bool isCurrent: index === backend.currentIndex
            readonly property bool isVideo: modelData.kind === "video"
            readonly property bool isImage: modelData.kind === "image"
            readonly property string thumb: modelData.thumbUrl || ""
            readonly property string coverUrl: tile.isVideo ? (strip.covers[modelData.path] || "") : ""
            readonly property string number: (index + 1) < 10 ? "0" + (index + 1) : "" + (index + 1)

            width: 114
            height: list.height

            Component.onCompleted: {
                if (tile.isVideo) backend.requestVideoCover(modelData.path)
            }

            // Soft active ring behind the frame
            Rectangle {
                anchors.horizontalCenter: frame.horizontalCenter
                y: frame.y - 4
                width: frame.width + 8
                height: frame.height + 8
                radius: 7
                color: "transparent"
                border.width: 1
                border.color: Theme.cobaltWash
                visible: tile.isCurrent
            }

            Rectangle {
                id: frame
                anchors.horizontalCenter: parent.horizontalCenter
                // 4px top space keeps the 4px outer ring (y = frame.y - 4) non-negative.
                y: Math.max(4, Math.round((tile.height - 108) / 2))
                width: 112
                height: 82
                radius: 4
                clip: true
                color: Theme.stage

                // Photo thumbnail: fit the whole image (panoramas stay whole) on a dark cell
                Image {
                    id: photo
                    anchors.fill: parent
                    visible: tile.isImage && status === Image.Ready
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    cache: true
                    smooth: true
                    source: tile.isImage ? tile.thumb : ""
                    sourceSize: Qt.size(224, 164)
                }

                Column {
                    anchors.centerIn: parent
                    spacing: 4
                    visible: tile.isImage && photo.status !== Image.Ready
                    Icon {
                        anchors.horizontalCenter: parent.horizontalCenter
                        name: photo.status === Image.Error ? "warning" : "image"
                        size: 17
                        color: photo.status === Image.Error ? "#D98A72" : Qt.rgba(0.97, 0.95, 0.92, 0.45)
                        weight: 1.6
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: photo.status === Image.Error ? "无法预览" : (modelData.label || "IMG")
                        color: photo.status === Image.Error ? "#D98A72" : Qt.rgba(0.97, 0.95, 0.92, 0.5)
                        font.family: backend.monoFamily
                        font.pixelSize: 8
                        font.letterSpacing: 0.8
                    }
                }

                // Real video cover frame (lazily extracted by the backend, cached on disk)
                Image {
                    id: videoCover
                    anchors.fill: parent
                    visible: tile.isVideo && status === Image.Ready
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    cache: true
                    smooth: true
                    source: tile.isVideo ? tile.coverUrl : ""
                    sourceSize: Qt.size(224, 164)
                }

                // Film-cell treatment layered above the cover
                Item {
                    anchors.fill: parent
                    visible: tile.isVideo

                    Rectangle {
                        anchors.fill: parent
                        color: videoCover.status === Image.Ready
                               ? Qt.rgba(0, 0, 0, 0.16) : "transparent"
                    }

                    Repeater {
                        model: 5
                        Rectangle {
                            x: 10 + index * 20
                            y: 4
                            width: 7
                            height: 4
                            radius: 1
                            color: Qt.rgba(1, 1, 1, 0.32)
                        }
                    }
                    Repeater {
                        model: 5
                        Rectangle {
                            x: 10 + index * 20
                            y: 74
                            width: 7
                            height: 4
                            radius: 1
                            color: Qt.rgba(1, 1, 1, 0.32)
                        }
                    }
                    Rectangle {
                        anchors.centerIn: parent
                        width: 28
                        height: 28
                        radius: 14
                        color: Qt.rgba(0, 0, 0, 0.45)
                        border.width: 1
                        border.color: Qt.rgba(1, 1, 1, 0.62)
                    }
                    Icon {
                        anchors.centerIn: parent
                        anchors.horizontalCenterOffset: 1
                        name: "play"
                        size: 11
                        color: Theme.cream
                    }
                }

                // Border overlay above thumbnails so light/white images never hide the frame
                Rectangle {
                    anchors.fill: parent
                    radius: 4
                    color: "transparent"
                    border.width: tile.isCurrent ? 2 : 1
                    border.color: tile.isCurrent ? Theme.cobalt : Qt.rgba(1, 1, 1, 0.16)
                    z: 3
                }

                Rectangle {
                    x: 6
                    y: 6
                    width: 22
                    height: 17
                    radius: 3
                    color: tile.isCurrent ? Theme.cobalt : Qt.rgba(0.02, 0.03, 0.04, 0.62)
                    z: 4
                    Text {
                        anchors.centerIn: parent
                        text: tile.number
                        color: Theme.cream
                        font.family: backend.monoFamily
                        font.pixelSize: 9
                        font.weight: Font.DemiBold
                    }
                }
            }

            Text {
                anchors.top: frame.bottom
                anchors.topMargin: 5
                anchors.horizontalCenter: parent.horizontalCenter
                width: 112
                text: modelData.name
                color: tile.isCurrent ? Theme.ink : Theme.inkSoft
                font.pixelSize: 10
                font.weight: tile.isCurrent ? Font.DemiBold : Font.Normal
                elide: Text.ElideMiddle
                horizontalAlignment: Text.AlignHCenter
            }

            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: Qt.PointingHandCursor
                onPressed: (mouse) => {
                    if (mouse.button === Qt.RightButton) {
                        backend.selectIndex(index)
                        var p = tile.mapToItem(strip, mouse.x, mouse.y)
                        strip.contextMenuRequested(index, p.x, p.y)
                    }
                }
                onClicked: (mouse) => {
                    if (mouse.button === Qt.LeftButton) backend.selectIndex(index)
                }
            }
        }
    }
}
