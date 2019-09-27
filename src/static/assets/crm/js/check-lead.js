var check = {}

check.lead = function () {
     $.ajax({
        type: "GET",
        url: '/ajax-check-lead',
        data: {phone: $('#phone').val()},
        success: function (results) {
            var msg = 'Số điện thoại chưa tồn tại';
            if(results.status){
                msg = 'Số điện thoại đã tồn tại';
            }
            var class_name = results.status ? 'success' : 'danger';
            var html = '<div class="alert alert-'+class_name+'">\n' +
                msg +
                '</div>'
            $('#result').html(html)
        }
    });
}
