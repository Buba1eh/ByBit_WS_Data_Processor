$(document).ready(function() {
    let socket = null

    // Добавляем новый контейнер при нажатии кнопки
    $('#addBox').on('click', function() {
        var newBox = $('<div class="box"> \
                <input class="pairName" type="text" placeholder="Название пары"> \
                <div class="close"> \
                    <span>x</span> \
                </div> \
                <div class="dataContainer"></div> \
            </div>');

        newBox.insertBefore('#addBox');

        $('.close span').on('click', function() {
            $(this).parent().parent().remove()
        })
    });

    // Удаляем контейнер при нажатии кнопки
    $('.close span').on('click', function() {
        $(this).parent().parent().remove()
    })

    // Отписываем от рассылки
    $('#unsubButton').on('click', function() {
        if(socket != null){
            socket.close()
            socket = null
        }
        $("#subButton").css("visibility", "visible")
        $("#unsubButton").css("visibility", "hidden")

    })

    // Подписываемся на рассылку
    $('#subButton').on('click', function () {
        // Проверяем, все ли поля заполнены
        let inputs = $('.pairName');
        let hasEmptyField = false;
        let pairs = []
        
        inputs.each(function() {
            let inputValue = $(this).val();
            
            if (!(inputValue.trim())) {
                $(this).addClass('error');
                hasEmptyField = true;
            } else {
                $(this).removeClass('error');
                pairs.push(inputValue)
            }
        });

        if (!hasEmptyField) {
            inputs.prop('disabled', true);
        }else{
            return
        }

        // Проверяем, был ли уже создан socket
        if(socket != null){
            socket.close()
            console.log("Closing previous socket!")
        }

        // Создаём WS-соединение и указываем callbackи
        let pingIntervalId
        socket = new WebSocket("ws://localhost:8000/ws")
        
        socket.onopen = function(event) {
            console.log("Connected to websocket!")

            // Прячем кнопку и показывает стоп
            $("#subButton").css("visibility", "hidden")
            $("#unsubButton").css("visibility", "visible")

            // Отправляем запрос на подписку
            const messageSubscribe = {
                    type: "subscribe",
                    topics: pairs,
                    interval: 0.200,
                    timestamp: new Date().toISOString()
            }
            socket.send(JSON.stringify(messageSubscribe))
            console.log("Sent subscribtion request")

            // Создаём интервал отправки ping
            pingIntervalId = setInterval(function() {
                const timestamp = new Date().toISOString()
                const messagePing = {
                    type: "ping",
                    timestamp: timestamp
                }
                socket.send(JSON.stringify(messagePing))
                console.log("Sent ping: ", timestamp)
            }, 5000)
        }

        socket.onmessage = function(event){
            const message = JSON.parse(event.data)
            if(message.type == "pong"){
                console.log("Received pong: ", message.timestamp)
            }
            if(message.type == "subscribe"){
                if(message.error){
                    console.log("Subscription error: ", message.errorMsg)
                }else{
                    console.log("Successfully subscribed!")
                }
            }
            if(message.type == "update" && message.data.topic != undefined){
                console.log("Message: ", message.data.topic)
                $('.box input').each(function() {
                    if($(this).val() == message.data.topic){
                        var $dataCont = $(this).next().next().empty()
                        $dataCont.append(message.data.body)
                        $dataCont.animate({
                            backgroundColor: '#ff5555'
                        }, 150, function(){
                            setTimeout(function() {
                                $dataCont.animate({
                                    backgroundColor: 'rgba(200, 200, 200, 0.5)'
                                }, 150)
                            }, 150)
                        })
                    }
                })
            }
        }

        socket.onclose = function(event){
            console.log("WS connection closed!")
            clearInterval(pingIntervalId)
            $("#subButton").css("visibility", "visible")
            $("#unsubButton").css("visibility", "hidden")
        }

        socket.onerror = function(error){
            console.log("WS error: ", error)
            clearInterval(pingIntervalId)
            $("#subButton").css("visibility", "visible")
            $("#unsubButton").css("visibility", "hidden")
        }
    })
});