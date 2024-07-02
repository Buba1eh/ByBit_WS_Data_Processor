function isNumeric(str) {
  if (typeof str != "string" && typeof str != "number") return false // we only process strings!  
  return !isNaN(str) && // use type coercion to parse the _entirety_ of the string (`parseFloat` alone does not do this)...
         !isNaN(parseFloat(str)) // ...and ensure strings of whitespace fail
}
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

        let inputs = $('.pairName')
        inputs.prop("disabled", false)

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
            if(message.type == "update"){
                //console.log("Message: ", message)
                let dataArray = message.data

                if(dataArray.length == 0){
                    return 
                }
                dataArray.map(function(item){
                    pairName = item.pairName
                    $('.box input').filter(function(){ return $(this).val() === pairName }).each(function(){

                        var $dataCont = $(this).next().next()
                        var $data = item.body

                        var to_animate = []
                        $.each($data, function(key, value) {
                            $field = $dataCont.find('#' + key)
                            if($field.length > 0){

                                $field.each(function() {
                                    var lastText = $(this).children().last().text()
                                    $(this).children().last().text(value)
                                    if(isNumeric(value)){
                                        if(parseFloat(lastText) > parseFloat(value)){
                                            $(this).children().last().css("color", "red")
                                            $(this).children().first().text(key + ': ↓')
                                        }else{
                                            $(this).children().last().css("color", "green")
                                            $(this).children().first().text(key + ': ↑')
                                        }
                                    }
                                    

                                    to_animate.push($(this))
                                })

                            } else {
                                $dataCont.append("<div id='" + key + "'>" + "<span>" + key + ": </span><span>" + value + "</span></div>")
                            }
                        })
                        to_animate.map(function(elem) {
                            elem.animate({
                                backgroundColor: "#DE3163"
                            }, 200).promise().done(function() {
                                $(this).animate({
                                    backgroundColor: "transparent"
                                }, 200)
                            })
                        
                        })
                    })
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