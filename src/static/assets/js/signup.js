

function showSignUp() {
	$('#login-screen').hide();
	$('#sign-up-screen').show();
	localStorage.setItem("authType", "signup");
}
function showLogIn() {
	$('#sign-up-screen').hide();
	$('#login-screen').show();
	localStorage.setItem("authType", "login");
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
