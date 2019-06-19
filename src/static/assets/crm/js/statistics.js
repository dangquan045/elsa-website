var statistics = {}
jQuery(document).ready(function () {
    const start_date = moment().set({ hour: '00', minute: '00' } )
    const end_date = moment(new Date()).add(1,'days').set({ hour: '00', minute: '00' } )
     $('#start_date').datetimepicker(
         {defaultDate: start_date}
     );
     $('#end_date').datetimepicker( {defaultDate: end_date});
    statistics.init()
})
statistics.init = function () {
    statistics.filterData()
}

statistics.filterData = function () {
    $('.loader').show();
    $.ajax({
        type: "GET",
        url: '/ajax-filters',
        data: $('#filter-form').serialize(),
        dataType: 'json',
        success: function (results) {
            $('#total').html(results.length);
            $('#table-filters').html(new EJS({url: '/assets/crm/tpl/statistics.ejs?v=1'}).render({filters: results}));
            $('.loader').hide();
        }
    });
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
            tempLink.setAttribute('download', 'filter-data-'+$('#created').val()+'.csv');
            tempLink.click();
            $('.loader').hide();
             $('#type-filter').val('json');
        }
    });
}


statistics.resetForm = function () {
    $('#filter-form')[0].reset();
}