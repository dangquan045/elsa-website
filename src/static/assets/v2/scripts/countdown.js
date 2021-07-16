
var x = setInterval(function() {
	if (document.body.contains(document.getElementById("hour"))) {
		// Get todays date and time
		var now = new Date();

		var hours = 23 - now.getHours();
		var minutes = 59 - now.getMinutes();
		var seconds = 60 - now.getSeconds();
		// Display the result in the element with id="demo"
		if (hours.toString().length === 1) {
			hours = '0' + hours;
		}
		if (minutes.toString().length === 1) {
			minutes = '0' + minutes;
		}
		if (seconds.toString().length === 1) {
			seconds = '0' + seconds;
		}
		document.getElementById("hour").innerHTML = hours;
		document.getElementById("minutes").innerHTML = minutes;
		document.getElementById("seconds").innerHTML = seconds;
	}
}, 10);
