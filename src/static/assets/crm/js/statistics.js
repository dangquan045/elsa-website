var statistics = {}
statistics.dataTable = {};
jQuery(document).ready(function () {
    const start_date = moment().set({hour: '00', minute: '00'})
    const end_date = moment(new Date()).add(1, 'days').set({hour: '00', minute: '00'})
    $('#start_date').datetimepicker(
        {defaultDate: start_date, format: 'MM/DD/YYYY'}
    );
    $('#end_date').datetimepicker({defaultDate: end_date, format: 'MM/DD/YYYY'});
    statistics.init()
})
statistics.init = function () {
    statistics.dataTable = $('#statistics-table').DataTable({
        "lengthChange": false,
        "searching": false,
        "ajax": {
            "url": "/ajax-filters",
            "type": "GET",
            "data": function (d) {
                return $('#filter-form').serialize();
            },
            "columns": [
                {"data": "membership"},
                {"data": "name"},
                {"data": "phone"},
                {"data": "email"},
                {"data": "lead_source"},
                {"data": "address"},
                {"data": "CRMID"},
                {"data": "utm_source"},
                {"data": "utm_campaign"},
                {"data": "facebook_adset"},
                {"data": "created"}
            ]
        }
    });
}

statistics.filterData = function () {
    statistics.dataTable.ajax.reload();
}

statistics.exportCSV = function () {
    $('#type-filter').val('csv');
    $('.loader').show();
    $.ajax({
        type: "GET",
        url: '/ajax-filters',
        data: $('#filter-form').serialize(),
        success: function (results) {
            var csvData = new Blob([results], {type: 'text/csv;charset=utf-8;'});
            var csvURL = window.URL.createObjectURL(csvData);
            var tempLink = document.createElement('a');
            tempLink.href = csvURL;
            tempLink.setAttribute('download', 'filter-data-' + $('#created').val() + '.csv');
            tempLink.click();
            $('.loader').hide();
            $('#type-filter').val('json');
        }
    });
}


statistics.resetForm = function () {
    $('#filter-form')[0].reset();
}