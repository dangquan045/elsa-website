const logs = {};
logs.send = function (message) {
    $.ajax({
        type: "POST",
        url: '/logit',
        data: {level: 'info', message: message},
        dataType: 'json',
        success: function (results) {

        }
    });
}