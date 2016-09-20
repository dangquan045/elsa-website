// Reedeem Voucher workflow

function showSignUp() {
	$('#login-screen').hide();
	$('#sign-up-screen').show();
}
function showLogIn() {
	$('#sign-up-screen').hide();
	$('#login-screen').show();
}

function back(currentDivId, prevDivId) {
		$('#' + currentDivId).hide();
		$('#' + prevDivId).show();
		if(currentDivId=="sign-up-screen") {
			$('#next-button-screen').hide();
		}
}

var hideoptions = {  "direction" : "left" ,  "mode" : "hide" };
var showoptions = {  "direction" : "right",  "mode" : "show" };

$('button#get-started-btn').on('click', function() {
  $('#get-started-screen').hide();
  $('#sign-up-screen').show();
  $('#next-button-screen').show();
})

// jQuery(window).load(function() {
//
//   $.ajax({
//     method: 'POST',
//     url: 'https://sus.elsanow.io/api/v1/account/login',
//     success: function(response) {
//       console.log('data', response  );
//     },
//     error: function(error) {
//       console.log('error', error);
//     }
//   });
//
// });
